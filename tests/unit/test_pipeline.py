import copy
from datetime import date
from pathlib import Path

import pytest

from attendance_synth.core import pipeline as pipeline_module
from attendance_synth.core.errors import NoValidVariation
from attendance_synth.core.models import AttendanceRow, DayKind, Report
from attendance_synth.core.pipeline import Pipeline, PipelineConfig
from attendance_synth.core.registry import ReportType


class FakePages:
    def pages(self, pdf_bytes):
        return ["page"]


class FakeOcr:
    def read(self, image, page=0):
        return []


class FakeRenderer:
    def render(self, report, source_pages):
        return str(report.rows[0].start_min).encode()


class FakeDetector:
    def score(self, tokens):
        return 1.0


class FakeParser:
    def parse(self, tokens, page_count):
        row = AttendanceRow(day=date(2022, 10, 2), kind=DayKind.WORK, start_min=480, end_min=900)
        return Report(kind="fake", rows=[row])


class ShiftStart:
    def apply(self, report, rng):
        out = copy.deepcopy(report)
        out.rows[0].start_min += rng.randint(-20, 20)
        return out


class KeepTotals:
    def recompute(self, report):
        return report


class AlwaysFails:
    def check(self, report):
        yield "always invalid"


class NeverFails:
    def check(self, report):
        return []


def build(monkeypatch, invariant, max_attempts=3):
    fake_type = ReportType(
        name="fake",
        spec_path=Path("unused.json"),
        detector=FakeDetector,
        parser=FakeParser,
        rules=lambda: [ShiftStart()],
        recalculator=KeepTotals,
        invariants=lambda: [invariant],
    )
    monkeypatch.setattr(pipeline_module, "all_types", lambda: {"fake": fake_type})
    return Pipeline(FakePages(), [], [], FakeOcr(), FakeRenderer(), PipelineConfig(max_attempts=max_attempts))


def test_same_seed_gives_same_output(monkeypatch):
    pipe = build(monkeypatch, NeverFails())
    assert pipe.run(b"", seed=7) == pipe.run(b"", seed=7)


def test_raises_when_no_valid_variation(monkeypatch):
    pipe = build(monkeypatch, AlwaysFails())
    with pytest.raises(NoValidVariation):
        pipe.run(b"", seed=1)