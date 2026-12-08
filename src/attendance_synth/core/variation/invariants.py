from __future__ import annotations

from typing import Iterator

from ..models import AttendanceRow, DayKind, Report


def _timed_rows(report: Report) -> Iterator[AttendanceRow]:
    for row in report.rows:
        if row.kind is DayKind.WORK and row.start_min is not None and row.end_min is not None:
            yield row


class EndAfterStart:
    def check(self, report: Report) -> Iterator[str]:
        for row in _timed_rows(report):
            if row.end_min <= row.start_min:
                yield f"{row.day}: end is not after start"


class TimesInWindow:
    def __init__(self, earliest_min: int = 300, latest_min: int = 1320) -> None:
        self._earliest = earliest_min
        self._latest = latest_min

    def check(self, report: Report) -> Iterator[str]:
        for row in _timed_rows(report):
            if row.start_min < self._earliest or row.end_min > self._latest:
                yield f"{row.day}: times outside the allowed window"


class DailyMinutesInRange:
    def __init__(self, min_minutes: int = 60, max_minutes: int = 720) -> None:
        self._min = min_minutes
        self._max = max_minutes

    def check(self, report: Report) -> Iterator[str]:
        for row in _timed_rows(report):
            if not self._min <= row.worked_min <= self._max:
                yield f"{row.day}: daily minutes {row.worked_min} out of range"


class MonthlyMinutesAtMost:
    def __init__(self, max_minutes: int = 19200) -> None:
        self._max = max_minutes

    def check(self, report: Report) -> Iterator[str]:
        total = sum(row.worked_min for row in _timed_rows(report))
        if total > self._max:
            yield f"monthly minutes {total} exceed {self._max}"


class BucketsMatchWorked:
    def check(self, report: Report) -> Iterator[str]:
        for row in _timed_rows(report):
            if row.rate_buckets and sum(row.rate_buckets.values()) != row.worked_min:
                yield f"{row.day}: rate buckets do not add up to worked minutes"