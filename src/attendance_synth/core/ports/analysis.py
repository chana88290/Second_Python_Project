from __future__ import annotations

from typing import Protocol, Sequence

from ..models import Report, Token


class ReportDetector(Protocol):
    def score(self, tokens: Sequence[Token]) -> float: ...


class ReportParser(Protocol):
    def parse(self, tokens: Sequence[Token], page_count: int) -> Report: ...