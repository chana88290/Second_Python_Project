from __future__ import annotations

from pathlib import Path
from typing import Any

from ...infra.spec_loader import load_spec

SPEC_PATH = Path(__file__).with_name("spec.json")


def load() -> dict[str, Any]:
    return load_spec(SPEC_PATH)