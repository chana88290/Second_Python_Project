from __future__ import annotations

from typing import Sequence

import numpy as np
import pymupdf

from ..core.ports import Image


class PyMuPdfPageSource:
    def __init__(self, dpi: int = 300) -> None:
        self._dpi = dpi

    def pages(self, pdf_bytes: bytes) -> Sequence[Image]:
        images: list[Image] = []
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as document:
            for page in document:
                pixmap = page.get_pixmap(dpi=self._dpi, colorspace=pymupdf.csRGB, alpha=False)
                flat = np.frombuffer(pixmap.samples, dtype=np.uint8)
                images.append(flat.reshape(pixmap.height, pixmap.width, pixmap.n).copy())
        return images