from __future__ import annotations

from typing import Any, Sequence

from ...core.ports import Invariant
from ...core.variation import (
    BucketsMatchWorked,
    DailyMinutesInRange,
    EndAfterStart,
    MonthlyMinutesAtMost,
    TimesInWindow,
)
from .config import load


def build_invariants(spec: dict[str, Any] | None = None) -> Sequence[Invariant]:
    data = spec if spec is not None else load()
    variation, limits = data["variation"], data["limits"]
    return [
        EndAfterStart(),
        TimesInWindow(variation["earliest_min"], variation["latest_min"]),
        DailyMinutesInRange(limits["min_daily_min"], limits["max_daily_min"]),
        MonthlyMinutesAtMost(limits["max_monthly_min"]),
        BucketsMatchWorked(),
    ]