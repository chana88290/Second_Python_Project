from __future__ import annotations

import io
import time
from typing import Sequence

from PIL import Image

_FIXED_DATE = time.gmtime(946684800)


def pages_to_pdf(images: Sequence[Image.Image], dpi: int = 300) -> bytes:
    first, *rest = images
    buffer = io.BytesIO()
    first.save(
        buffer,
        format="PDF",
        resolution=float(dpi),
        save_all=True,
        append_images=rest,
        creationDate=_FIXED_DATE,
        modDate=_FIXED_DATE,
    )
    return buffer.getvalue()