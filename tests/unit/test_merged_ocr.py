from attendance_synth.core.models import Box, Token
from attendance_synth.infra.ocr import MergedOcr
from attendance_synth.infra.ocr.merged import is_numeric


def make_token(text, x, confidence=0.9):
    return Token(text, Box(x, 0, x + 50, 30), confidence)


class FakeEngine:
    def __init__(self, tokens):
        self._tokens = tokens

    def read(self, image, page=0):
        return self._tokens


def merged(primary, numeric):
    return MergedOcr(FakeEngine(primary), FakeEngine(numeric)).read(None)


def test_numeric_reading_replaces_overlapping_digit_tokens():
    result = merged([make_token("650", 100)], [make_token("6.50", 102)])
    assert [t.text for t in result] == ["6.50"]


def test_non_digit_tokens_are_kept():
    result = merged([make_token("word", 200)], [make_token("1", 200)])
    assert "word" in [t.text for t in result]


def test_low_confidence_numeric_tokens_are_ignored():
    result = merged([make_token("650", 100)], [make_token("6.50", 100, confidence=0.3)])
    assert [t.text for t in result] == ["650"]


def test_primary_is_kept_when_numeric_pass_misses_the_cell():
    result = merged([make_token("08:00", 100)], [])
    assert [t.text for t in result] == ["08:00"]


def test_is_numeric_accepts_only_digit_like_text():
    assert is_numeric("0,00") and is_numeric("02/10/2022")
    assert not is_numeric("abc1") and not is_numeric("%")