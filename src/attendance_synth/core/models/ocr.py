from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Box:
    x0: int
    y0: int
    x1: int
    y1: int


@dataclass(frozen=True)
class Token:
    text: str
    box: Box
    confidence: float
    page: int = 0


@dataclass
class Cell:
    column: str
    text: str
    box: Box
    confidence: float = 1.0
    needs_review: bool = False
    page: int = 0