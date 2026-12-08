from __future__ import annotations

from typing import Any, Callable, Sequence, TypeVar

from ...core.errors import ParseFailure
from ...core.models import AttendanceRow, Cell, DayKind, Report, Token
from ...core.values import hours_to_minutes, normalize_decimal, parse_clock, parse_date
from ...infra.layout import ColumnAssigner, RowClusterer, best_reading, drop_noise, merge_tokens
from .config import load

T = TypeVar("T")


class Parser:
    def __init__(self, spec: dict[str, Any] | None = None) -> None:
        self._spec = spec if spec is not None else load()

    def parse(self, tokens: Sequence[Token], page_count: int) -> Report:
        rows = self._rows(drop_noise(tokens))
        assigner = ColumnAssigner(self._spec["slots"])
        assigner.fit(rows)
        parsed: list[AttendanceRow] = []
        last_index = -1
        for index, row in enumerate(rows):
            attendance = self._build_row(assigner.assign(row))
            if attendance is not None:
                parsed.append(attendance)
                last_index = index
        if not parsed:
            raise ParseFailure("no attendance rows found")
        report = Report(kind=self._spec["name"], rows=parsed, page_count=page_count)
        report.summary_cells = self._summary(rows[last_index + 1:], assigner)
        return report

    def _rows(self, tokens: Sequence[Token]) -> list[list[Token]]:
        clusterer = RowClusterer()
        rows: list[list[Token]] = []
        for page in sorted({token.page for token in tokens}):
            rows.extend(clusterer.rows([token for token in tokens if token.page == page]))
        return rows

    def _build_row(self, grouped: dict[str, list[Token]]) -> AttendanceRow | None:
        day = parse_date(" ".join(token.text for token in grouped["date"]), self._spec["date_format"])
        if day is None:
            return None
        places = self._spec["decimal_places"]
        start = self._value(grouped, "entry", parse_clock)
        end = self._value(grouped, "exit", parse_clock)
        pause = self._value(grouped, "break", parse_clock)
        buckets: dict[str, int] = {}
        for name in self._spec["buckets"]:
            value = self._value(grouped, name, lambda text: normalize_decimal(text, places))
            if value is not None:
                buckets[name] = hours_to_minutes(value)
        complete = start is not None and end is not None
        return AttendanceRow(
            day=day,
            kind=DayKind.WORK if complete else DayKind.EMPTY,
            start_min=start,
            end_min=end,
            break_min=pause or 0,
            rate_buckets=buckets,
            cells=self._cells(grouped),
        )

    def _value(self, grouped: dict[str, list[Token]], name: str, parse: Callable[[str], T | None]) -> T | None:
        reading = best_reading(grouped[name], parse)
        return None if reading is None else reading[0]

    def _cells(self, grouped: dict[str, list[Token]]) -> dict[str, Cell]:
        cells: dict[str, Cell] = {}
        for name, group in grouped.items():
            if group:
                cells[name] = self._merge(name, group)
        return cells

    def _merge(self, name: str, group: Sequence[Token]) -> Cell:
        return merge_tokens(name, group, self._spec["review_below"])

    def _is_number(self, token: Token) -> bool:
        return normalize_decimal(token.text, None) is not None

    def _summary(self, tail: Sequence[Sequence[Token]], assigner: ColumnAssigner) -> dict[str, Cell]:
        keys = list(self._spec["summary"]["cells"])
        row_columns = [key[len("row:"):] for key in keys if key.startswith("row:")]
        box_count = sum(key.startswith("box:") for key in keys)
        numeric_rows = [row for row in tail if any(self._is_number(token) for token in row)]
        if not numeric_rows:
            raise ParseFailure("summary row not found")
        cells: dict[str, Cell] = {}
        row_cells = self._cells(assigner.assign(numeric_rows[0]))
        for column in row_columns:
            if column in row_cells:
                cells[f"row:{column}"] = row_cells[column]
        box_rows = numeric_rows[1:]
        if len(box_rows) < box_count:
            raise ParseFailure("summary box not found")
        for index in range(box_count):
            value = next(token for token in box_rows[index] if self._is_number(token))
            cells[f"box:{index}"] = self._merge(f"box:{index}", [value])
        return cells