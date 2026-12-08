from __future__ import annotations

from statistics import median
from typing import Sequence

from ...core.errors import ParseFailure
from ...core.models import Token


def _center_x(token: Token) -> float:
    return (token.box.x0 + token.box.x1) / 2


class ColumnAssigner:
    def __init__(self, slots: Sequence[str]) -> None:
        self._slots = tuple(slots)
        self._centers: list[float] = []

    def fit(self, rows: Sequence[Sequence[Token]]) -> None:
        complete = [sorted(row, key=_center_x) for row in rows if len(row) == len(self._slots)]
        if not complete:
            raise ParseFailure("no row matches the expected slot count")
        self._centers = [
            median(_center_x(row[index]) for row in complete) for index in range(len(self._slots))
        ]

    def assign(self, row: Sequence[Token]) -> dict[str, list[Token]]:
        if not self._centers:
            raise ParseFailure("column assigner is not fitted")
        cells: dict[str, list[Token]] = {name: [] for name in dict.fromkeys(self._slots)}
        for token in sorted(row, key=_center_x):
            nearest = min(
                range(len(self._centers)),
                key=lambda i: abs(self._centers[i] - _center_x(token)),
            )
            cells[self._slots[nearest]].append(token)
        return cells