from __future__ import annotations

from typing import Sequence

from ...core.models import Token


def _center_y(token: Token) -> float:
    return (token.box.y0 + token.box.y1) / 2


class RowClusterer:
    def __init__(self, tolerance_ratio: float = 0.6) -> None:
        self._tolerance_ratio = tolerance_ratio

    def rows(self, tokens: Sequence[Token]) -> list[list[Token]]:
        if not tokens:
            return []
        heights = sorted(token.box.y1 - token.box.y0 for token in tokens)
        tolerance = self._tolerance_ratio * heights[len(heights) // 2]
        ordered = sorted(tokens, key=_center_y)
        groups: list[list[Token]] = [[ordered[0]]]
        for token in ordered[1:]:
            current = groups[-1]
            mean_y = sum(_center_y(member) for member in current) / len(current)
            if abs(_center_y(token) - mean_y) <= tolerance:
                current.append(token)
            else:
                groups.append([token])
        return [sorted(group, key=lambda member: member.box.x0) for group in groups]