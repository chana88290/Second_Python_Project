import random
from datetime import date

from attendance_synth.core.models import AttendanceRow, DayKind, Report
from attendance_synth.core.variation import (
    BucketsMatchWorked,
    DailyMinutesInRange,
    EndAfterStart,
    MonthlyMinutesAtMost,
    ShiftTimes,
    TimesInWindow,
    scale_buckets,
)
from attendance_synth.report_types.type_a.invariants import build_invariants
from attendance_synth.report_types.type_a.recalc import Recalculator
from attendance_synth.report_types.type_a.rules import build_rules


def work_row(day, start=480, end=900, pause=30, buckets=None):
    buckets = buckets or {"p100": 390, "p125": 0, "p150": 0, "shabbat": 0}
    return AttendanceRow(day, DayKind.WORK, start, end, pause, dict(buckets))


def sample_report(count=6):
    rows = [work_row(date(2022, 10, index + 1)) for index in range(count)]
    rows.append(AttendanceRow(date(2022, 10, 20), DayKind.EMPTY))
    return Report("type_a", rows)


def vary(report, seed):
    rng = random.Random(seed)
    for rule in build_rules():
        report = rule.apply(report, rng)
    return Recalculator().recompute(report)


def test_same_seed_gives_same_result():
    first, second = vary(sample_report(), 5), vary(sample_report(), 5)
    assert [(r.start_min, r.end_min) for r in first.rows] == [(r.start_min, r.end_min) for r in second.rows]


def test_different_seeds_give_different_results():
    first, second = vary(sample_report(), 1), vary(sample_report(), 2)
    assert [r.start_min for r in first.rows] != [r.start_min for r in second.rows]


def test_every_row_is_varied_independently():
    varied = vary(sample_report(), 3)
    assert len({(r.start_min, r.end_min) for r in varied.rows if r.kind is DayKind.WORK}) > 1


def test_source_report_is_not_modified():
    report = sample_report()
    vary(report, 4)
    assert report.rows[0].start_min == 480


def test_empty_rows_are_untouched():
    varied = vary(sample_report(), 4)
    assert varied.rows[-1].start_min is None


def test_variation_keeps_all_invariants_across_many_seeds():
    for seed in range(200):
        varied = vary(sample_report(), seed)
        problems = [m for inv in build_invariants() for m in inv.check(varied)]
        assert problems == [], (seed, problems)


def test_recalculation_moves_minutes_into_the_rows_own_bucket():
    report = Recalculator().recompute(sample_report(1))
    shifted = ShiftTimes(max_shift_min=0, duration_jitter_min=0).apply(report, random.Random(0))
    shifted.rows[0].end_min += 30
    row = Recalculator().recompute(shifted).rows[0]
    assert row.rate_buckets["p100"] == 420
    assert row.rate_buckets["shabbat"] == 0


def test_totals_are_derived_from_rows():
    report = Recalculator().recompute(sample_report(3))
    assert report.totals["days"] == 3
    assert report.totals["total"] == 3 * 390
    assert report.totals["break"] == 90
    assert report.totals["p100"] == 3 * 390


def test_recalculation_is_idempotent():
    once = Recalculator().recompute(vary(sample_report(), 9))
    twice = Recalculator().recompute(once)
    assert once.totals == twice.totals
    assert [r.rate_buckets for r in once.rows] == [r.rate_buckets for r in twice.rows]


def test_scale_buckets_keeps_exact_sum_and_proportions():
    scaled = scale_buckets({"a": 300, "b": 100, "c": 0}, 401, "a")
    assert sum(scaled.values()) == 401
    assert scaled["c"] == 0 and scaled["a"] > scaled["b"]


def test_scale_buckets_uses_fallback_when_empty():
    assert scale_buckets({"a": 0, "b": 0}, 60, "a") == {"a": 60, "b": 0}


def test_invariants_detect_violations():
    bad = Report("t", [work_row(date(2022, 10, 1), start=900, end=480)])
    assert list(EndAfterStart().check(bad))
    assert list(DailyMinutesInRange().check(Report("t", [work_row(date(2022, 10, 1), 480, 500)])))
    assert list(TimesInWindow(300, 600).check(Report("t", [work_row(date(2022, 10, 1), 480, 900)])))
    assert list(MonthlyMinutesAtMost(100).check(sample_report()))
    mismatch = work_row(date(2022, 10, 1), buckets={"p100": 10})
    assert list(BucketsMatchWorked().check(Report("t", [mismatch])))