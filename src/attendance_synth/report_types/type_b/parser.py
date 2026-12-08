from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from statistics import median
from typing import Any, Sequence

from ...core.errors import ParseFailure
from ...core.models import AttendanceRow, DayKind, Report, Token
from ...core.values import (
    hours_to_minutes,
    is_mostly_numeric,
    normalize_decimal,
    parse_clock,
    parse_date,
)
from ...infra.layout import ColumnAssigner, RowClusterer, best_reading, drop_noise, merge_tokens
from .config import load


@dataclass
class _Reading:
    y: float
    grouped: dict[str, list[Token]]
    day: date | None
    entry: tuple[int, float]
    exit: tuple[int, float]
    total: tuple[int, float]


@dataclass
class _Candidate:
    y: float
    grouped: dict[str, list[Token]]
    day: date | None
    start: int
    end: int
    repaired: str = ""


def _center_y(token: Token) -> float:
    return (token.box.y0 + token.box.y1) / 2


class Parser:
    def __init__(self, spec: dict[str, Any] | None = None) -> None:
        self._spec = spec if spec is not None else load()

    def parse(self, tokens: Sequence[Token], page_count: int) -> Report:
        rows = self._rows([token for token in drop_noise(tokens) if is_mostly_numeric(token.text)])
        assigner = ColumnAssigner(self._spec["slots"])
        assigner.fit(rows)
        candidates = self._candidates(rows, assigner)
        if len(candidates) < 2:
            raise ParseFailure("fewer than two attendance rows found")
        report = Report(kind=self._spec["name"], rows=self._build_rows(candidates), page_count=page_count)
        self._read_header(report, rows, candidates[0].y)
        return report

    def _rows(self, tokens: Sequence[Token]) -> list[list[Token]]:
        clusterer = RowClusterer()
        rows: list[list[Token]] = []
        for page in sorted({token.page for token in tokens}):
            rows.extend(clusterer.rows([token for token in tokens if token.page == page]))
        return rows

    def _candidates(self, rows: Sequence[Sequence[Token]], assigner: ColumnAssigner) -> list[_Candidate]:
        readings = [reading for row in rows if (reading := self._read(row, assigner)) is not None]
        typical = self._typical_times(readings)
        return [self._reconcile(reading, typical) for reading in readings]

    def _read(self, row: Sequence[Token], assigner: ColumnAssigner) -> _Reading | None:
        places = self._spec["decimal_places"]
        grouped = assigner.assign(row)
        entry = best_reading(grouped["entry"], parse_clock)
        exit_ = best_reading(grouped["exit"], parse_clock)
        total = best_reading(grouped["total"], lambda text: normalize_decimal(text, places))
        if entry is None or exit_ is None or total is None:
            return None
        date_text = " ".join(token.text for token in grouped["date"])
        day = parse_date(date_text, self._spec["date_format"])
        total_minutes = (hours_to_minutes(total[0]), total[1])
        return _Reading(sum(map(_center_y, row)) / len(row), grouped, day, entry, exit_, total_minutes)

    def _typical_times(self, readings: Sequence[_Reading]) -> tuple[float, float] | None:
        consistent = [r for r in readings if abs(r.exit[0] - r.entry[0] - r.total[0]) <= 1]
        if len(consistent) < 3:
            return None
        return median(r.entry[0] for r in consistent), median(r.exit[0] for r in consistent)

    def _reconcile(self, reading: _Reading, typical: tuple[float, float] | None) -> _Candidate:
        (start, start_confidence), (end, end_confidence) = reading.entry, reading.exit
        total_minutes, total_confidence = reading.total
        if abs(end - start - total_minutes) <= 1:
            return self._candidate(reading, start, end, "")
        weakest = min((start_confidence, "entry"), (end_confidence, "exit"), (total_confidence, "total"))[1]
        options = {
            "total": (start, end),
            "exit": (start, start + total_minutes),
            "entry": (end - total_minutes, end),
        }
        choice = weakest
        if typical is not None:
            def deviation(name: str) -> float:
                return abs(options[name][0] - typical[0]) + abs(options[name][1] - typical[1])

            closest = min(options, key=deviation)
            if deviation(weakest) - deviation(closest) >= self._spec["plausibility_gap"]:
                choice = closest
        return self._candidate(reading, *options[choice], choice)

    def _candidate(self, reading: _Reading, start: int, end: int, repaired: str) -> _Candidate:
        return _Candidate(reading.y, reading.grouped, reading.day, start, end, repaired)

    def _pitch(self, candidates: Sequence[_Candidate]) -> float:
        gaps = [later.y - earlier.y for earlier, later in zip(candidates, candidates[1:])]
        smallest = min(gaps)
        return median(gap for gap in gaps if gap <= 1.3 * smallest)

    def _build_rows(self, candidates: Sequence[_Candidate]) -> list[AttendanceRow]:
        pitch = self._pitch(candidates)
        steps = [round((candidate.y - candidates[0].y) / pitch) for candidate in candidates]
        votes = Counter(
            candidate.day.toordinal() - step
            for candidate, step in zip(candidates, steps)
            if candidate.day is not None
        )
        if not votes:
            raise ParseFailure("no readable dates")
        base = votes.most_common(1)[0][0]
        rows: list[AttendanceRow] = []
        for candidate, step in zip(candidates, steps):
            day = date.fromordinal(base + step)
            cells = {
                name: merge_tokens(name, group, self._spec["review_below"])
                for name, group in candidate.grouped.items()
                if group
            }
            if "date" in cells and candidate.day != day:
                cells["date"].needs_review = True
            if candidate.repaired in cells:
                cells[candidate.repaired].needs_review = True
            rows.append(AttendanceRow(day, DayKind.WORK, candidate.start, candidate.end, 0, {}, cells=cells))
        return rows

    def _read_header(self, report: Report, rows: Sequence[Sequence[Token]], table_top: float) -> None:
        fields = self._spec["header_fields"]
        values = self._header_values(rows, table_top, len(fields))
        for name, token in zip(fields, values):
            key = f"header:{name}"
            report.summary_cells[key] = merge_tokens(key, [token], self._spec["review_below"])
        rate = normalize_decimal(report.summary_cells["header:rate"].text, self._spec["decimal_places"])
        if rate is None:
            raise ParseFailure("hourly rate not readable")
        report.header["rate"] = str(rate)

    def _header_values(self, rows: Sequence[Sequence[Token]], table_top: float, count: int) -> list[Token]:
        minimum = self._spec["header_min_confidence"]
        candidates: list[tuple[float, Token]] = []
        for row in rows:
            y = sum(map(_center_y, row)) / len(row)
            if y >= table_top:
                break
            readable = [token for token in row if token.confidence >= minimum]
            if readable:
                candidates.append((y, readable[0]))
        for start in range(len(candidates) - count, -1, -1):
            window = candidates[start:start + count]
            gaps = [later[0] - earlier[0] for earlier, later in zip(window, window[1:])]
            if max(gaps) <= 1.3 * min(gaps):
                return [token for _, token in window]
        raise ParseFailure("header values not found")