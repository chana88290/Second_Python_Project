from __future__ import annotations

import copy
from decimal import ROUND_HALF_UP, Decimal

from ...core.models import DayKind, Report


class Recalculator:
    def recompute(self, report: Report) -> Report:
        if "rate" not in report.header:
            raise ValueError("hourly rate is missing from the report header")
        result = copy.deepcopy(report)
        work = [row for row in result.rows if row.kind is DayKind.WORK]
        total = sum(row.worked_min for row in work)
        rate = Decimal(result.header["rate"])
        cents = (Decimal(total) * rate / 60 * 100).to_integral_value(rounding=ROUND_HALF_UP)
        result.totals = {"total": total, "pay": int(cents)}
        return result