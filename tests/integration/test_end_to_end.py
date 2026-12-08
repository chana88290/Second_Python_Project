import shutil
from pathlib import Path

import pytest

from attendance_synth.cli import build_pipeline

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
SAMPLE_FILES = sorted(SAMPLES.glob("*/*.pdf"))
HAS_TESSERACT = bool(shutil.which("tesseract")) or Path("C:/Program Files/Tesseract-OCR/tesseract.exe").exists()

needs_ocr = pytest.mark.skipif(not HAS_TESSERACT, reason="Tesseract is not installed")


@pytest.fixture(scope="module")
def pipeline():
    return build_pipeline()


@needs_ocr
@pytest.mark.parametrize("path", SAMPLE_FILES, ids=lambda path: path.name)
def test_same_seed_gives_identical_output(pipeline, path):
    source = path.read_bytes()
    first = pipeline.run(source, 7)
    assert first.startswith(b"%PDF")
    assert first == pipeline.run(source, 7)


@needs_ocr
@pytest.mark.parametrize("path", SAMPLE_FILES, ids=lambda path: path.name)
def test_generated_report_can_be_processed_again(pipeline, path):
    generated = pipeline.run(path.read_bytes(), 3)
    assert pipeline.run(generated, 4).startswith(b"%PDF")