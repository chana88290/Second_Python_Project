import random
from datetime import date

import numpy as np
import pytest

from attendance_synth.core.models import AttendanceRow, Box, Cell, DayKind, Report
from attendance_synth.infra.render import OverlayRenderer
from attendance_synth.report_types.type_b.config import load
from attendance_synth.report_types.type_b.invariants import build_invariants
from attendance_synth.report_types.type_b.recalc import Recalculator
from attendance_synth.report_types.type_b.rules import build_rules


def work_row(index):
    return AttendanceRow(date(2022, 9, index + 1), DayKind.WORK, 510, 720, 0)


def sample_report(count=8):
    report = Report("type_b", [work_row(index) for index in range(count)])
    report.header["rate"] = "30.65"
    return report


def vary(report, seed):
    rng = random.Random(seed)
    for rule in build_rules():
        report = rule.apply(report, rng)
    return Recalculator().recompute(report)


def test_totals_and_pay_follow_the_rows():
    assert Recalculator().recompute(sample_report(24)).totals == {"total": 5040, "pay": 257460}


def test_pay_is_derived_from_minutes_not_from_rounded_hours():
    report = sample_report(1)
    report.rows[0].start_min, report.rows[0].end_min = 481, 665
    report.header["rate"] = "32.35"
    assert Recalculator().recompute(report).totals["pay"] == 9921


def test_missing_rate_fails_clearly():
    report = sample_report(2)
    report.header.clear()
    with pytest.raises(ValueError):
        Recalculator().recompute(report)


def test_same_seed_gives_same_result_and_rows_differ():
    first, second = vary(sample_report(), 5), vary(sample_report(), 5)
    assert [(r.start_min, r.end_min) for r in first.rows] == [(r.start_min, r.end_min) for r in second.rows]
    assert len({(r.start_min, r.end_min) for r in first.rows}) > 1


def test_variation_keeps_all_invariants_across_many_seeds():
    for seed in range(200):
        varied = vary(sample_report(24), seed)
        problems = [m for inv in build_invariants() for m in inv.check(varied)]
        assert problems == [], (seed, problems)


def test_header_shows_recomputed_hours_and_pay():
    report = sample_report(2)
    report.totals = {"total": 5053, "pay": 258124}
    box = Box(10, 10, 60, 30)
    report.summary_cells = {
        "header:days": Cell("header:days", "20", box),
        "header:total": Cell("header:total", "84.00", box),
        "header:rate": Cell("header:rate", "m30.65", box),
        "header:pay": Cell("header:pay", "2,574.60", box),
    }
    for row in report.rows:
        row.cells = {
            "entry": Cell("entry", "8:30", box),
            "exit": Cell("exit", "12:00", box),
            "total": Cell("total", "3.50", box),
        }
    texts = []

    class Recorder:
        def restyle(self, image, box, text, align="center", margin=2, bold=False):
            texts.append(text)

    OverlayRenderer({"type_b": load()}, painter=Recorder()).render(report, [np.full((100, 100), 255, np.uint8)])
    assert "84.22" in texts and "2,581.24" in texts
    assert "20" not in texts and "30.65" not in texts