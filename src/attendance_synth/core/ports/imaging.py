from __future__ import annotations

from typing import Any, Protocol, Sequence

from ..models import Report, Token

Image = Any


class PageSource(Protocol):
    def pages(self, pdf_bytes: bytes) -> Sequence[Image]: ...


class ImageFilter(Protocol):
    def __call__(self, image: Image) -> Image: ...


class OcrEngine(Protocol):
    def read(self, image: Image, page: int = 0) -> list[Token]: ...


class Renderer(Protocol):
    def render(self, report: Report, source_pages: Sequence[Image]) -> bytes: ...