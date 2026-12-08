from __future__ import annotations

from statistics import median
from typing import Iterable

from ...core.models import AttendanceRow, Box, Report


class CellGeometry:
    def __init__(self, columns: Iterable[str]) -> None:
        self._columns = tuple(columns)
        self._shapes: dict[str, tuple[float, float, float]] = {}

    def fit(self, report: Report) -> None:
        for name in self._columns:
            cells = [row.cells[name] for row in report.rows if name in row.cells]
            if not cells:
                continue
            self._shapes[name] = (
                median((cell.box.x0 + cell.box.x1) / 2 for cell in cells),
                median(cell.box.x1 - cell.box.x0 for cell in cells),
                median(cell.box.y1 - cell.box.y0 for cell in cells),
            )

    def box_for(self, row: AttendanceRow, column: str) -> Box:
        centre, width, height = self._shapes[column]
        present = [name for name in self._columns if name in row.cells and name in self._shapes]
        baseline = median(row.cells[name].box.y1 for name in present)
        drift = median(
            (row.cells[name].box.x0 + row.cells[name].box.x1) / 2 - self._shapes[name][0]
            for name in present
        )
        centre += drift
        return Box(
            round(centre - width / 2),
            round(baseline - height),
            round(centre + width / 2),
            round(baseline),
        )

    def typical_height(self) -> int:
        return round(median(height for _, _, height in self._shapes.values()))