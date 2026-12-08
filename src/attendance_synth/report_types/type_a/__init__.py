from ...core.registry import ReportType, register
from .config import SPEC_PATH
from .detector import Detector
from .invariants import build_invariants
from .parser import Parser
from .recalc import Recalculator
from .rules import build_rules


@register
def build() -> ReportType:
    return ReportType(
        name="type_a",
        spec_path=SPEC_PATH,
        detector=Detector,
        parser=Parser,
        rules=build_rules,
        recalculator=Recalculator,
        invariants=build_invariants,
    )