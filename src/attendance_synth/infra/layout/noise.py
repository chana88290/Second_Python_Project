from __future__ import annotations

from typing import Iterable

from ...core.models import Token


def has_content(token: Token) -> bool:
    return any(char.isalnum() for char in token.text)


def drop_noise(tokens: Iterable[Token]) -> list[Token]:
    return [token for token in tokens if has_content(token)]