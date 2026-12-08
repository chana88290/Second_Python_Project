from __future__ import annotations

from pathlib import Path

from PIL import ImageFont

_REGULAR = (
    "C:/Windows/Fonts/arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_BOLD = (
    "C:/Windows/Fonts/arialbd.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
_REFERENCE_SIZE = 100


def find_font(path: str | None = None, bold: bool = False) -> str:
    if path is not None:
        if not Path(path).exists():
            raise FileNotFoundError(f"font file not found: {path}")
        return path
    for candidate in _BOLD if bold else _REGULAR:
        if Path(candidate).exists():
            return candidate
    raise FileNotFoundError("no usable font found, pass an explicit font path")


class FontBook:
    def __init__(self, path: str | None = None, bold: bool = False) -> None:
        self._path = find_font(path, bold)
        self._digit_ratio = self._measure_digit_ratio()
        self._cache: dict[int, ImageFont.FreeTypeFont] = {}

    def for_height(self, digit_height: int) -> ImageFont.FreeTypeFont:
        size = max(6, round(digit_height / self._digit_ratio))
        if size not in self._cache:
            self._cache[size] = ImageFont.truetype(self._path, size)
        return self._cache[size]

    def _measure_digit_ratio(self) -> float:
        font = ImageFont.truetype(self._path, _REFERENCE_SIZE)
        _, top, _, bottom = font.getbbox("0")
        return (bottom - top) / _REFERENCE_SIZE