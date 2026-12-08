from __future__ import annotations

import shutil
from pathlib import Path

import pytesseract

from ...core.models import Box, Token
from ...core.ports import Image

_WINDOWS_DEFAULT = Path("C:/Program Files/Tesseract-OCR/tesseract.exe")


class TesseractOcr:
    def __init__(
        self,
        languages: str = "heb+eng",
        psm: int = 6,
        min_confidence: float = 0.0,
        executable: str | None = None,
    ) -> None:
        self._languages = languages
        self._psm = psm
        self._min_confidence = min_confidence
        command = executable or shutil.which("tesseract")
        if command is None and _WINDOWS_DEFAULT.exists():
            command = str(_WINDOWS_DEFAULT)
        if command:
            pytesseract.pytesseract.tesseract_cmd = command

    def read(self, image: Image, page: int = 0) -> list[Token]:
        data = pytesseract.image_to_data(
            image,
            lang=self._languages,
            config=f"--psm {self._psm}",
            output_type=pytesseract.Output.DICT,
        )
        tokens: list[Token] = []
        for index, raw_text in enumerate(data["text"]):
            text = raw_text.strip()
            confidence = float(data["conf"][index]) / 100.0
            if not text or confidence < self._min_confidence:
                continue
            left, top = data["left"][index], data["top"][index]
            width, height = data["width"][index], data["height"][index]
            box = Box(left, top, left + width, top + height)
            tokens.append(Token(text, box, confidence, page))
        return tokens