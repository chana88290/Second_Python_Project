from __future__ import annotations

import cv2

from ...core.ports import Image


class Denoise:
    def __init__(self, kernel_size: int = 3) -> None:
        self._kernel_size = kernel_size

    def __call__(self, image: Image) -> Image:
        return cv2.medianBlur(image, self._kernel_size)