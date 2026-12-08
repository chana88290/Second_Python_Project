from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from .ocr import Cell


class DayKind(Enum):
    WORK = "work"
    REST = "rest"
    HOLIDAY = "holiday"
    EMPTY = "empty"


@dataclass
class AttendanceRow:
    day: date
    kind: DayKind
    start_min: int | None = None
    end_min: int | None = None
    break_min: int = 0
    rate_buckets: dict[str, int] = field(default_factory=dict)
    note: str = ""
    cells: dict[str, Cell] = field(default_factory=dict)

    @property
    def worked_min(self) -> int:
        if self.start_min is None or self.end_min is None:
            return 0
        return max(0, self.end_min - self.start_min - self.break_min)


@dataclass
class Report:
    kind: str
    rows: list[AttendanceRow]
    header: dict[str, str] = field(default_factory=dict)
    totals: dict[str, int] = field(default_factory=dict)
    page_count: int = 1
    summary_cells: dict[str, Cell] = field(default_factory=dict)