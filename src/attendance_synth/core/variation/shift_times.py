from __future__ import annotations

import copy
import random

from ..models import DayKind, Report


class ShiftTimes:
    def __init__(
        self,
        max_shift_min: int = 20,
        duration_jitter_min: int = 15,
        earliest_min: int = 300,
        latest_min: int = 1320,
    ) -> None:
        self._max_shift = max_shift_min
        self._jitter = duration_jitter_min
        self._earliest = earliest_min
        self._latest = latest_min

    def apply(self, report: Report, rng: random.Random) -> Report:
        varied = copy.deepcopy(report)
        for row in varied.rows:
            if row.kind is DayKind.WORK and row.start_min is not None and row.end_min is not None:
                row.start_min, row.end_min = self._vary(row.start_min, row.end_min, rng)
        return varied

    def _vary(self, start: int, end: int, rng: random.Random) -> tuple[int, int]:
        shift = rng.randint(-self._max_shift, self._max_shift)
        jitter = rng.randint(-self._jitter, self._jitter)
        new_start = start + shift
        new_end = new_start + (end - start) + jitter
        if new_start < self._earliest:
            new_end += self._earliest - new_start
            new_start = self._earliest
        if new_end > self._latest:
            new_start -= new_end - self._latest
            new_end = self._latest
        return new_start, new_end