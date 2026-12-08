from __future__ import annotations

from typing import Callable, Sequence, TypeVar

from ...core.models import Box, Cell, Token

T = TypeVar("T")


def merge_tokens(name: str, group: Sequence[Token], review_below: float) -> Cell:
    box = Box(
        min(token.box.x0 for token in group),
        min(token.box.y0 for token in group),
        max(token.box.x1 for token in group),
        max(token.box.y1 for token in group),
    )
    confidence = min(token.confidence for token in group)
    text = " ".join(token.text for token in group)
    return Cell(name, text, box, confidence, confidence < review_below, group[0].page)


def best_reading(group: Sequence[Token], parse: Callable[[str], T | None]) -> tuple[T, float] | None:
    readings = [(parse(token.text), token.confidence) for token in group]
    valid = [(value, confidence) for value, confidence in readings if value is not None]
    return max(valid, key=lambda item: item[1]) if valid else None