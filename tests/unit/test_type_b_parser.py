from datetime import date

import pytest

from attendance_synth.core.errors import ParseFailure
from attendance_synth.core.models import Box, Token
from attendance_synth.report_types.type_b.parser import Parser

TOP = 1000
PITCH = 54


def put(text, column, y, confidence=0.9):
    x = 100 + 60 * column
    return Token(text, Box(x, y, x + 50, y + 30), confidence)


def table_row(step, date_text, entry="8:30", exit_="12:00", total="3.50", exit_confidence=0.9):
    y = TOP + PITCH * step
    return [
        put(total, 0, y),
        put(exit_, 1, y, exit_confidence),
        put(entry, 2, y),
        put("day", 3, y),
        put(date_text, 4, y),
    ]


def header_tokens():
    values = ["20", "84.00", "m30.65", "2,574.60"]
    tokens = []
    for index, value in enumerate(values):
        y = 400 + 56 * index
        tokens += [put(value, 1, y), put("label", 4, y)]
    return tokens


def sample_tokens():
    rows = [
        table_row(0, "1/9/22"),
        table_row(1, "2/9/22"),
        [put("xx", column, TOP + PITCH * 2) for column in range(5)],
        table_row(3, "???"),
        table_row(4, "5/9/22"),
    ]
    return header_tokens() + [token for row in rows for token in row]


def test_only_rows_with_times_become_attendance_rows():
    report = Parser().parse(sample_tokens(), 1)
    assert len(report.rows) == 4


def test_missing_days_follow_the_row_spacing_and_unreadable_dates_are_inferred():
    report = Parser().parse(sample_tokens(), 1)
    assert [row.day for row in report.rows] == [
        date(2022, 9, 1), date(2022, 9, 2), date(2022, 9, 4), date(2022, 9, 5),
    ]


def test_times_become_minutes_without_a_break():
    row = Parser().parse(sample_tokens(), 1).rows[0]
    assert (row.start_min, row.end_min, row.break_min) == (510, 720, 0)
    assert row.worked_min == 210


def test_misread_exit_is_repaired_from_the_total():
    tokens = sample_tokens()
    tokens = [t for t in tokens if t.box.y0 != TOP + PITCH] + table_row(1, "2/9/22", exit_="14:00", exit_confidence=0.3)
    row = Parser().parse(tokens, 1).rows[1]
    assert row.end_min == 720
    assert row.cells["exit"].needs_review


def test_header_values_are_located():
    report = Parser().parse(sample_tokens(), 1)
    assert [report.summary_cells[f"header:{name}"].text for name in ("days", "total", "rate", "pay")] == [
        "20", "84.00", "m30.65", "2,574.60",
    ]
    assert report.header["rate"] == "30.65"


def test_too_few_rows_fail_clearly():
    with pytest.raises(ParseFailure):
        Parser().parse(header_tokens() + table_row(0, "1/9/22"), 1)

def test_stray_number_row_below_the_header_is_ignored():
    stray = [put("22", 1, 400 + 56 * 3 + 109), put("label", 4, 400 + 56 * 3 + 109)]
    report = Parser().parse(sample_tokens() + stray, 1)
    assert [report.summary_cells[f"header:{name}"].text for name in ("days", "total", "rate", "pay")] == [
        "20", "84.00", "m30.65", "2,574.60",
    ]


def test_missing_header_row_fails_clearly():
    tokens = [token for token in sample_tokens() if token.box.y0 != 400]
    with pytest.raises(ParseFailure):
        Parser().parse(tokens, 1)

def many_rows(count=6):
    return [token for step in range(count) for token in table_row(step, f"{step + 1}/9/22")]


def test_confident_misread_is_repaired_from_the_typical_times_of_the_report():
    bad = [
        put("3.50", 0, TOP + PITCH * 6, 0.5),
        put("17:00", 1, TOP + PITCH * 6, 0.9),
        put("8:30", 2, TOP + PITCH * 6, 0.9),
        put("day", 3, TOP + PITCH * 6),
        put("7/9/22", 4, TOP + PITCH * 6),
    ]
    report = Parser().parse(header_tokens() + many_rows() + bad, 1)
    assert report.rows[-1].end_min == 720
    assert report.rows[-1].cells["exit"].needs_review