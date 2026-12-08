from __future__ import annotations

from ...core.models import Box, Token
from ...core.ports import Image, OcrEngine

_NUMERIC_CHARS = frozenset("0123456789.,:/-%")


def contains_digit(text: str) -> bool:
    return any(char.isdigit() for char in text)


def is_numeric(text: str) -> bool:
    return contains_digit(text) and all(char in _NUMERIC_CHARS for char in text)


def _area(box: Box) -> int:
    return max(0, box.x1 - box.x0) * max(0, box.y1 - box.y0)


def overlap_ratio(first: Box, second: Box) -> float:
    width = min(first.x1, second.x1) - max(first.x0, second.x0)
    height = min(first.y1, second.y1) - max(first.y0, second.y0)
    if width <= 0 or height <= 0:
        return 0.0
    smaller = min(_area(first), _area(second))
    return width * height / smaller if smaller else 0.0


class MergedOcr:
    def __init__(
        self,
        primary: OcrEngine,
        numeric: OcrEngine,
        min_confidence: float = 0.6,
        min_overlap: float = 0.3,
    ) -> None:
        self._primary = primary
        self._numeric = numeric
        self._min_confidence = min_confidence
        self._min_overlap = min_overlap

    def read(self, image: Image, page: int = 0) -> list[Token]:
        numeric_tokens = [
            token
            for token in self._numeric.read(image, page)
            if is_numeric(token.text) and token.confidence >= self._min_confidence
        ]
        kept = [
            token
            for token in self._primary.read(image, page)
            if not self._superseded(token, numeric_tokens)
        ]
        return kept + numeric_tokens

    def _superseded(self, token: Token, numeric_tokens: list[Token]) -> bool:
        if not contains_digit(token.text):
            return False
        return any(overlap_ratio(token.box, other.box) >= self._min_overlap for other in numeric_tokens)