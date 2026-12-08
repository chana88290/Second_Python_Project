from __future__ import annotations

from typing import Sequence

from ...core.errors import ParseFailure
from ...core.models import Token
from .parser import Parser


class Detector:
    def score(self, tokens: Sequence[Token]) -> float:
        try:
            Parser().parse(tokens, 1)
        except ParseFailure:
            return 0.0
        return 1.0