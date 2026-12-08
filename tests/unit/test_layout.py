from attendance_synth.core.models import Box, Token
from attendance_synth.infra.layout import RowClusterer, drop_noise


def token(text, x, y, height=30):
    return Token(text, Box(x, y, x + 60, y + height), 0.9)


def test_tokens_at_same_height_share_a_row():
    tokens = [token("b", 200, 100), token("a", 100, 104), token("c", 100, 200)]
    rows = RowClusterer().rows(tokens)
    assert [[t.text for t in row] for row in rows] == [["a", "b"], ["c"]]


def test_rows_are_ordered_top_to_bottom():
    tokens = [token("low", 0, 400), token("high", 0, 50), token("mid", 0, 200)]
    rows = RowClusterer().rows(tokens)
    assert [row[0].text for row in rows] == ["high", "mid", "low"]


def test_empty_input_gives_no_rows():
    assert RowClusterer().rows([]) == []


def test_noise_tokens_are_dropped():
    tokens = [token("|", 0, 0), token("6.50", 0, 0), token("%", 0, 0)]
    assert [t.text for t in drop_noise(tokens)] == ["6.50"]

import pytest

from attendance_synth.core.errors import ParseFailure
from attendance_synth.infra.layout import ColumnAssigner

SLOTS = ["num", "time", "day", "day", "date"]
XS = [100, 200, 300, 340, 420]


def column_token(text, x):
    return Token(text, Box(x - 20, 0, x + 20, 30), 0.9)


def fitted_assigner():
    rows = [[column_token(str(i), x + (i % 3)) for i, x in enumerate(XS)] for _ in range(5)]
    assigner = ColumnAssigner(SLOTS)
    assigner.fit(rows)
    return assigner


def test_merged_tokens_still_land_in_the_right_column():
    row = [column_token("n", 103), column_token("t", 198), column_token("MERGED", 320), column_token("d", 421)]
    cells = fitted_assigner().assign(row)
    assert [t.text for t in cells["day"]] == ["MERGED"]
    assert [t.text for t in cells["date"]] == ["d"]


def test_two_slots_with_one_name_collect_both_tokens():
    row = [column_token("a", 300), column_token("b", 340)]
    cells = fitted_assigner().assign(row)
    assert [t.text for t in cells["day"]] == ["a", "b"]


def test_fit_fails_without_a_complete_row():
    with pytest.raises(ParseFailure):
        ColumnAssigner(SLOTS).fit([[column_token("x", 1)]])