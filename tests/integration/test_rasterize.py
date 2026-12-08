from pathlib import Path

import pytest

from attendance_synth.infra.rasterize_pymupdf import PyMuPdfPageSource

SAMPLES = Path(__file__).resolve().parents[2] / "samples"


@pytest.mark.parametrize(
    "name",
    ["dev/a_r_9.pdf", "dev/n_r_5_n.pdf", "holdout/a_r_25.pdf", "holdout/n_r_10_n.pdf"],
)
def test_pdf_becomes_image(name):
    pages = PyMuPdfPageSource(dpi=200).pages((SAMPLES / name).read_bytes())
    assert len(pages) >= 1
    height, width, channels = pages[0].shape
    assert channels == 3
    assert height > 500 and width > 500