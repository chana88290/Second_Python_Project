from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from ...core.models import Box
from .fonts import FontBook


def _as_color(values) -> int | tuple[int, ...]:
    array = np.atleast_1d(values)
    if array.size == 1:
        return int(array[0])
    return tuple(int(item) for item in array)


class CellPainter:
    def __init__(self, regular: FontBook | None = None, bold: FontBook | None = None) -> None:
        self._regular = regular
        self._bold = bold

    def restyle(
        self,
        image: Image.Image,
        box: Box,
        text: str,
        align: str = "center",
        margin: int = 2,
        bold: bool = False,
    ) -> None:
        left = max(0, box.x0 - margin)
        top = max(0, box.y0 - margin)
        right = min(image.width, box.x1 + margin)
        bottom = min(image.height, box.y1 + margin)
        region = np.asarray(image.crop((left, top, right, bottom)))
        background = _as_color(np.percentile(region, 90, axis=(0, 1)))
        ink = _as_color(np.percentile(region, 2, axis=(0, 1)))
        draw = ImageDraw.Draw(image)
        draw.rectangle((left, top, right - 1, bottom - 1), fill=background)
        font = self._fonts(bold).for_height(box.y1 - box.y0)
        if align == "right":
            draw.text((box.x1, box.y1), text, font=font, fill=ink, anchor="rs")
        else:
            draw.text(((box.x0 + box.x1) / 2, box.y1), text, font=font, fill=ink, anchor="ms")

    def _fonts(self, bold: bool) -> FontBook:
        if bold:
            if self._bold is None:
                self._bold = FontBook(bold=True)
            return self._bold
        if self._regular is None:
            self._regular = FontBook()
        return self._regular