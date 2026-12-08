from __future__ import annotations

import cv2

from ...core.ports import Image


class Binarize:
    def __init__(self, block_size: int = 35, offset: int = 15) -> None:
        self._block_size = block_size
        self._offset = offset

    def __call__(self, image: Image) -> Image:
        return cv2.adaptiveThreshold(
            image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, self._block_size, self._offset
        )