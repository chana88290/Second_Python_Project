from __future__ import annotations

import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

_CLOCK = re.compile(r"^\D*(\d{1,2})[:;](\d{2})\D*$")
_NOT_DECIMAL = re.compile(r"[^0-9.,]")


def parse_clock(text: str) -> int | None:
    match = _CLOCK.match(text.strip())
    if match is None:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2))
    if minutes > 59:
        return None
    return hours * 60 + minutes


def normalize_decimal(text: str, places: int | None = 2) -> Decimal | None:
    cleaned = _NOT_DECIMAL.sub("", text)
    cleaned = cleaned.replace(",", "") if "," in cleaned and "." in cleaned else cleaned.replace(",", ".")
    if not cleaned or cleaned.count(".") > 1:
        return None
    if places is not None and "." not in cleaned and len(cleaned) > places:
        cleaned = f"{cleaned[:-places]}.{cleaned[-places:]}"
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def hours_to_minutes(hours: Decimal) -> int:
    return int((hours * 60).to_integral_value(rounding=ROUND_HALF_UP))


def parse_date(text: str, fmt: str) -> date | None:
    try:
        return datetime.strptime(text.strip(), fmt).date()
    except ValueError:
        return None

def format_clock(minutes: int, pad_hours: bool = True) -> str:
    hours, remainder = divmod(minutes, 60)
    return f"{hours:02d}:{remainder:02d}" if pad_hours else f"{hours}:{remainder:02d}"


def format_hours(minutes: int, places: int = 2) -> str:
    quantum = Decimal(1).scaleb(-places)
    value = (Decimal(minutes) / 60).quantize(quantum, rounding=ROUND_HALF_UP)
    return f"{value:.{places}f}"

def format_short_hours(minutes: int, places: int = 2) -> str:
    text = format_hours(minutes, places)
    return text.rstrip("0").rstrip(".") if "." in text else text

def format_money(cents: int) -> str:
    return f"{Decimal(cents) / 100:,.2f}"


def is_mostly_numeric(text: str, ratio: float = 0.6) -> bool:
    stripped = text.strip()
    if not stripped:
        return False
    numeric = sum(char.isdigit() or char in ".,:/" for char in stripped)
    return numeric / len(stripped) >= ratio and any(char.isdigit() for char in stripped)