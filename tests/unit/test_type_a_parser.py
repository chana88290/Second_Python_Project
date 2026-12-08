from datetime import date

import pytest

from attendance_synth.core.errors import ParseFailure
from attendance_synth.core.models import Box, DayKind, Token
from attendance_synth.report_types.type_a.parser import Parser


def put(text, column, y, confidence=0.9):
    x = 100 + 60 * column
    return Token(text, Box(x, y, x + 50, y + 30), confidence)


def data_row(y, date_text, entry, exit_, pause, total, buckets):
    values = [*buckets[::-1], total, pause, exit_, entry, "place", "day1", "day2", date_text]
    return [put(value, index, y) for index, value in enumerate(values)]


def sample_tokens():
    header = [put(f"h{i}", i, 0) for i in range(12)]
    first = data_row(40, "02/10/2022", "08:00", "15:00", "00:30", "6.50", ["6.50", "0.00", "0.00", "0.00"])
    second = data_row(80, "08/10/2022", "08:00", "15:00", "00:30", "6.50", ["0.00", "0.00", "0.00", "650"])
    summary_values = {11: "22", 5: "11:00", 4: "143.00", 3: "117.00", 2: "0.00", 1: "6.50", 0: "19.50"}
    summary = [put(text, column, 120) for column, text in summary_values.items()]
    box = []
    for index, value in enumerate(["22", "143", "117", "0", "6.5", "19.5", "0", "0"]):
        box += [put(value, 9, 160 + 40 * index), put("label", 11, 160 + 40 * index)]
    return header + first + second + summary + box


def test_rows_are_parsed_and_header_is_skipped():
    report = Parser().parse(sample_tokens(), 1)
    assert [row.day for row in report.rows] == [date(2022, 10, 2), date(2022, 10, 8)]


def test_times_and_breaks_become_minutes():
    row = Parser().parse(sample_tokens(), 1).rows[0]
    assert (row.start_min, row.end_min, row.break_min) == (480, 900, 30)
    assert row.worked_min == 390
    assert row.kind is DayKind.WORK


def test_lost_decimal_point_is_repaired():
    row = Parser().parse(sample_tokens(), 1).rows[1]
    assert row.rate_buckets == {"p100": 0, "p125": 0, "p150": 0, "shabbat": 390}


def test_cells_keep_text_and_position():
    cell = Parser().parse(sample_tokens(), 1).rows[0].cells["entry"]
    assert cell.text == "08:00"
    assert cell.box.y0 == 40


def test_low_confidence_cells_are_flagged():
    tokens = sample_tokens()
    tokens[12 + 7] = put("08:00", 7, 40, confidence=0.3)
    cell = Parser().parse(tokens, 1).rows[0].cells["entry"]
    assert cell.needs_review


def test_empty_input_fails_clearly():
    with pytest.raises(ParseFailure):
        Parser().parse([], 1)


def test_summary_row_and_box_are_located():
    report = Parser().parse(sample_tokens(), 1)
    assert report.summary_cells["row:total"].text == "143.00"
    assert report.summary_cells["row:break"].text == "11:00"
    assert report.summary_cells["row:date"].text == "22"
    assert report.summary_cells["box:0"].text == "22"
    assert report.summary_cells["box:4"].text == "6.5"
    assert len([key for key in report.summary_cells if key.startswith("box:")]) == 8


def test_missing_summary_box_fails_clearly():
    tokens = [token for token in sample_tokens() if token.box.y0 < 280]
    with pytest.raises(ParseFailure):
        Parser().parse(tokens, 1)

def test_stray_token_in_a_cell_does_not_corrupt_its_value():
    tokens = sample_tokens() + [Token("5", Box(60, 40, 90, 70), 0.4)]
    row = Parser().parse(tokens, 1).rows[0]
    assert row.rate_buckets == {"p100": 390, "p125": 0, "p150": 0, "shabbat": 0}