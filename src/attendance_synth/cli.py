from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core.errors import AttendanceSynthError
from .core.pipeline import Pipeline
from .core.registry import all_types
from .infra.ocr import MergedOcr, TesseractOcr
from .infra.preprocess import Denoise, Deskew, Grayscale, RemoveLines
from .infra.rasterize_pymupdf import PyMuPdfPageSource
from .infra.render import OverlayRenderer
from .infra.spec_loader import load_spec
from .report_types import load_all


def build_pipeline(dpi: int = 300) -> Pipeline:
    load_all()
    specs = {name: load_spec(report_type.spec_path) for name, report_type in all_types().items()}
    scale = dpi / 300
    return Pipeline(
        page_source=PyMuPdfPageSource(dpi),
        prepare=[Grayscale(), Denoise(), Deskew()],
        ocr_filters=[RemoveLines(min_length=round(100 * scale))],
        ocr=MergedOcr(TesseractOcr(psm=6), TesseractOcr(languages="eng", psm=6)),
        renderer=OverlayRenderer(specs, dpi=dpi),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="attendance-synth",
        description="Generate a plausible variation of a scanned attendance report.",
    )
    parser.add_argument("input", type=Path, help="source PDF")
    parser.add_argument("output", type=Path, help="destination PDF")
    parser.add_argument("--seed", type=int, default=0, help="random seed, same seed gives the same output")
    parser.add_argument("--dpi", type=int, default=300, help="rasterization resolution")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        result = build_pipeline(arguments.dpi).run(arguments.input.read_bytes(), arguments.seed)
    except AttendanceSynthError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_bytes(result)
    print(f"written: {arguments.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())