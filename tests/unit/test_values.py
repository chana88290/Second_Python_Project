from datetime import date
from decimal import Decimal

from attendance_synth.core.values import hours_to_minutes, normalize_decimal, parse_clock, parse_date, format_short_hours, is_mostly_numeric, format_money


def test_clock_parsing():
    assert parse_clock("08:00") == 480
    assert parse_clock("00:30") == 30
    assert parse_clock("11;00") == 660


def test_clock_rejects_decimals_and_bad_minutes():
    assert parse_clock("6.50") is None
    assert parse_clock("08:75") is None
    assert parse_clock("-") is None


def test_decimal_repairs_lost_point():
    assert normalize_decimal("650") == Decimal("6.50")
    assert normalize_decimal("767") == Decimal("7.67")


def test_decimal_repairs_comma_and_stray_marks():
    assert normalize_decimal("0,00") == Decimal("0.00")
    assert normalize_decimal("650\u201c") == Decimal("6.50")


def test_decimal_keeps_valid_values():
    assert normalize_decimal("143.00") == Decimal("143.00")


def test_decimal_rejects_garbage():
    assert normalize_decimal("") is None
    assert normalize_decimal(".") is None
    assert normalize_decimal("1.2.3") is None


def test_hours_to_minutes_rounds_to_whole_minutes():
    assert hours_to_minutes(Decimal("6.50")) == 390
    assert hours_to_minutes(Decimal("7.67")) == 460


def test_date_parsing_handles_padded_and_unpadded():
    assert parse_date("02/10/2022", "%d/%m/%Y") == date(2022, 10, 2)
    assert parse_date("1/9/22", "%d/%m/%y") == date(2022, 9, 1)
    assert parse_date("2", "%d/%m/%Y") is None

def test_short_hours_trims_trailing_zeros():
    assert format_short_hours(8580) == "143"
    assert format_short_hours(8568) == "142.8"
    assert format_short_hours(390) == "6.5"
    assert format_short_hours(0) == "0"
    assert format_short_hours(6000) == "100"


def test_plain_numbers_skip_the_lost_point_repair():
    assert normalize_decimal("143", None) == Decimal("143")
    assert normalize_decimal("143") == Decimal("1.43")

def test_clock_tolerates_trailing_marks():
    assert parse_clock("8:30.") == 510

def test_thousands_separator_is_removed():
    assert normalize_decimal("2,574.60") == Decimal("2574.60")
    assert normalize_decimal("0,00") == Decimal("0.00")

def test_money_and_numeric_detection():
    assert format_money(257460) == "2,574.60"
    assert is_mostly_numeric("m30.65")
    assert not is_mostly_numeric("D3")
    assert not is_mostly_numeric("label")