from __future__ import annotations

import copy
from typing import Any

from ...core.models import DayKind, Report
from ...core.variation import scale_buckets
from .config import load


class Recalculator:
    def __init__(self, spec: dict[str, Any] | None = None) -> None:
        data = spec if spec is not None else load()
        self._buckets = tuple(data["buckets"])
        self._fallback = self._buckets[0]

    def recompute(self, report: Report) -> Report:
        result = copy.deepcopy(report)
        for row in result.rows:
            if row.kind is DayKind.WORK:
                current = row.rate_buckets or dict.fromkeys(self._buckets, 0)
                row.rate_buckets = scale_buckets(current, row.worked_min, self._fallback)
        result.totals = self._totals(result)
        return result

    def _totals(self, report: Report) -> dict[str, int]:
        work = [row for row in report.rows if row.kind is DayKind.WORK]
        totals = {
            "days": len(work),
            "total": sum(row.worked_min for row in work),
            "break": sum(row.break_min for row in work),
        }
        for name in self._buckets:
            totals[name] = sum(row.rate_buckets.get(name, 0) for row in work)
        return totals