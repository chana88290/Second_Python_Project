from __future__ import annotations

import cv2
import numpy as np

from ...core.ports import Image


class RemoveLines:
    def __init__(self, min_length: int = 100, level: int = 30, grow: int = 1) -> None:
        self._min_length = min_length
        self._level = level
        self._grow = grow

    def __call__(self, image: Image) -> Image:
        ink = 255 - image
        horizontal = cv2.morphologyEx(
            ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (self._min_length, 1))
        )
        vertical = cv2.morphologyEx(
            ink, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, self._min_length))
        )
        rules = (np.maximum(horizontal, vertical) > self._level).astype(np.uint8)
        if self._grow:
            size = 2 * self._grow + 1
            rules = cv2.dilate(rules, np.ones((size, size), np.uint8))
        cleaned = image.copy()
        cleaned[rules > 0] = 255
        return cleaned