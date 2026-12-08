from datetime import date

import numpy as np
from PIL import Image, ImageDraw

from attendance_synth.core.models import AttendanceRow, Box, Cell, DayKind, Report
from attendance_synth.core.values import format_clock, format_hours
from attendance_synth.infra.render import CellPainter, FontBook, OverlayRenderer
from attendance_synth.report_types.type_a.config import load


class RecordingPainter:
    def __init__(self):
        self.calls = []
        self.aligns = []
        self.bolds = []

    def restyle(self, image, box, text, align="center", margin=2, bold=False):
        self.calls.append((image.size, text, box))
        self.aligns.append(align)
        self.bolds.append(bold)

def cell(column, text, page=0):
    return Cell(column, text, Box(10, 10, 60, 30), 0.9, False, page)


def report_with(start, end, page=0):
    cells = {
        "entry": cell("entry", "08:00", page),
        "exit": cell("exit", "15:00", page),
        "total": cell("total", "6.50", page),
        "p100": cell("p100", "650", page),
    }
    row = AttendanceRow(date(2022, 10, 2), DayKind.WORK, start, end, 30, {"p100": end - start - 30}, cells=cells)
    return Report("type_a", [row])


def render(report, pages):
    painter = RecordingPainter()
    OverlayRenderer({"type_a": load()}, painter=painter).render(report, pages)
    return painter.calls


def blank(width=200, height=100):
    return np.full((height, width), 255, np.uint8)


def test_only_changed_cells_are_redrawn():
    calls = render(report_with(487, 900), [blank()])
    assert [text for _, text, _ in calls] == ["08:07", "6.38", "6.38"]


def test_unchanged_values_are_left_alone_even_when_misread():
    assert render(report_with(480, 900), [blank()]) == []


def test_cell_is_drawn_on_its_own_page():
    calls = render(report_with(487, 900, page=1), [blank(200, 100), blank(160, 80)])
    assert {size for size, _, _ in calls} == {(160, 80)}


def test_render_produces_a_pdf():
    data = OverlayRenderer({"type_a": load()}).render(report_with(487, 900), [blank()])
    assert data.startswith(b"%PDF")


def test_painter_changes_only_the_cell_area():
    fonts = FontBook()
    image = Image.new("L", (300, 120), 255)
    draw = ImageDraw.Draw(image)
    draw.text((100, 70), "08:00", font=fonts.for_height(30), fill=20, anchor="ls")
    left, top, right, bottom = draw.textbbox((100, 70), "08:00", font=fonts.for_height(30), anchor="ls")
    before = np.asarray(image).copy()
    CellPainter(fonts).restyle(image, Box(left, top, right, bottom), "07:48")
    after = np.asarray(image)
    assert (before != after).any()
    mask = np.ones_like(before, dtype=bool)
    mask[top - 4:bottom + 4, left - 4:right + 4] = False
    assert np.array_equal(before[mask], after[mask])


def test_formatting_helpers():
    assert format_clock(487) == "08:07"
    assert format_clock(487, pad_hours=False) == "8:07"
    assert format_hours(460) == "7.67"
    assert format_hours(393) == "6.55"
    assert format_hours(8568) == "142.80"
    assert format_hours(0) == "0.00"


def row_at(index, start, entry_box):
    top = 10 + 50 * index
    standard = lambda left: Box(left, top, left + 50, top + 20)
    cells = {
        "entry": Cell("entry", "08:00", entry_box or standard(100), 0.9),
        "exit": Cell("exit", "15:00", standard(200), 0.9),
        "total": Cell("total", "6.50", standard(300), 0.9),
        "p100": Cell("p100", "6.50", standard(400), 0.9),
    }
    return AttendanceRow(date(2022, 10, index + 1), DayKind.WORK, start, 900, 30, {"p100": 900 - start - 30}, cells=cells)


def test_oversized_cell_is_drawn_with_the_columns_normal_geometry():
    outlier = Box(20, 40, 150, 80)
    rows = [row_at(0, 487, None), row_at(1, 487, outlier), row_at(2, 487, None)]
    painter = RecordingPainter()
    OverlayRenderer({"type_a": load()}, painter=painter).render(Report("type_a", rows), [blank(600, 200)])
    entry_boxes = [box for _, text, box in painter.calls if text == "08:07"]
    assert entry_boxes == [Box(100, 10, 150, 30), Box(100, 60, 150, 80), Box(100, 110, 150, 130)]


def summary_cell(column, text, left):
    return Cell(column, text, Box(left, 300, left + 60, 320), 0.9)


def test_summary_cells_show_recomputed_totals():
    report = report_with(480, 900)
    report.totals = {"days": 22, "total": 8568, "break": 660, "p100": 7021, "p125": 0, "p150": 383, "shabbat": 1164}
    report.summary_cells = {
        "row:total": summary_cell("total", "143.00", 200),
        "row:break": summary_cell("break", "11:00", 300),
        "row:date": summary_cell("date", "22", 400),
        "box:1": summary_cell("box:1", "143", 500),
        "box:4": summary_cell("box:4", "6.5", 600),
    }
    painter = RecordingPainter()
    OverlayRenderer({"type_a": load()}, painter=painter).render(report, [blank(800, 400)])
    assert sorted(text for _, text, _ in painter.calls) == ["142.8", "142.80", "6.38"]
    assert set(painter.aligns) == {"right"}


def test_right_alignment_keeps_the_right_edge():
    fonts = FontBook()
    image = Image.new("L", (300, 80), 255)
    draw = ImageDraw.Draw(image)
    draw.text((200, 50), "000", font=fonts.for_height(30), fill=20, anchor="rs")
    left, top, right, bottom = draw.textbbox((200, 50), "000", font=fonts.for_height(30), anchor="rs")
    CellPainter(fonts).restyle(image, Box(left, top, right, bottom), "7", "right", 1)
    ink_columns = np.where((np.asarray(image) < 128).any(axis=0))[0]
    assert right - 3 <= ink_columns.max() <= right
    assert ink_columns.min() > left + 20

def test_row_drift_moves_all_boxes_of_the_row_together():
    rows = [row_at(0, 487, None), row_at(1, 487, None), row_at(2, 487, None)]
    for moved in rows[2].cells.values():
        moved.box = Box(moved.box.x0 + 8, moved.box.y0, moved.box.x1 + 8, moved.box.y1)
    painter = RecordingPainter()
    OverlayRenderer({"type_a": load()}, painter=painter).render(Report("type_a", rows), [blank(600, 200)])
    entry_boxes = [box for _, text, box in painter.calls if text == "08:07"]
    assert entry_boxes[2].x0 == entry_boxes[0].x0 + 8


def test_bold_is_requested_only_when_the_spec_asks_for_it():
    spec = load()
    painter = RecordingPainter()
    OverlayRenderer({"type_a": spec}, painter=painter).render(report_with(487, 900), [blank()])
    assert set(painter.bolds) == {False}
    spec["render"]["bold"] = True
    painter = RecordingPainter()
    OverlayRenderer({"type_a": spec}, painter=painter).render(report_with(487, 900), [blank()])
    assert set(painter.bolds) == {True}