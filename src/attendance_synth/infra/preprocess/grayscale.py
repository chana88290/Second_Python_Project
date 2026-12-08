from __future__ import annotations

import cv2

from ...core.ports import Image


class Grayscale:
    def __call__(self, image: Image) -> Image:
        if image.ndim == 2:
            return image
        return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)