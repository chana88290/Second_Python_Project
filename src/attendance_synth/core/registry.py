from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

from .errors import UnknownReportType
from .ports import (
    Invariant,
    Recalculator,
    ReportDetector,
    ReportParser,
    VariationRule,
)


@dataclass(frozen=True)
class ReportType:
    name: str
    spec_path: Path
    detector: Callable[[], ReportDetector]
    parser: Callable[[], ReportParser]
    rules: Callable[[], Sequence[VariationRule]]
    recalculator: Callable[[], Recalculator]
    invariants: Callable[[], Sequence[Invariant]]


_REGISTRY: dict[str, ReportType] = {}


def register(factory: Callable[[], ReportType]) -> Callable[[], ReportType]:
    report_type = factory()
    _REGISTRY[report_type.name] = report_type
    return factory


def all_types() -> dict[str, ReportType]:
    return dict(_REGISTRY)


def get(name: str) -> ReportType:
    try:
        return _REGISTRY[name]
    except KeyError:
        raise UnknownReportType(name) from None