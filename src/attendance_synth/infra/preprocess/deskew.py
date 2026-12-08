from __future__ import annotations

import cv2
import numpy as np

from ...core.ports import Image


class Deskew:
    def __init__(self, max_angle: float = 5.0, step: float = 0.25, work_size: int = 1000) -> None:
        self._max_angle = max_angle
        self._step = step
        self._work_size = work_size

    def __call__(self, image: Image) -> Image:
        angle = self._estimate_angle(image)
        if abs(angle) < self._step / 2:
            return image
        height, width = image.shape[:2]
        matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
        return cv2.warpAffine(
            image, matrix, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )

    def _estimate_angle(self, image: Image) -> float:
        gray = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        scale = min(1.0, self._work_size / max(gray.shape))
        small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        _, ink = cv2.threshold(small, 0, 1, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        ink = ink.astype(np.float32)
        height, width = ink.shape
        center = (width / 2, height / 2)
        best_angle, best_score = 0.0, -1.0
        for angle in np.arange(-self._max_angle, self._max_angle + self._step, self._step):
            matrix = cv2.getRotationMatrix2D(center, float(angle), 1.0)
            rotated = cv2.warpAffine(ink, matrix, (width, height), flags=cv2.INTER_NEAREST)
            score = float(np.var(rotated.sum(axis=1)))
            if score > best_score:
                best_angle, best_score = float(angle), score
        return best_angle