from __future__ import annotations

from typing import Any, Sequence

from ...core.ports import VariationRule
from ...core.variation import ShiftTimes
from .config import load


def build_rules(spec: dict[str, Any] | None = None) -> Sequence[VariationRule]:
    settings = (spec if spec is not None else load())["variation"]
    return [ShiftTimes(**settings)]