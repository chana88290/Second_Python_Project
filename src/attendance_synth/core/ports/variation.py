from __future__ import annotations

import random
from datetime import date
from typing import Iterable, Protocol

from ..models import Report


class VariationRule(Protocol):
    def apply(self, report: Report, rng: random.Random) -> Report: ...


class Recalculator(Protocol):
    def recompute(self, report: Report) -> Report: ...


class Invariant(Protocol):
    def check(self, report: Report) -> Iterable[str]: ...


class Calendar(Protocol):
    def is_rest_day(self, day: date) -> bool: ...