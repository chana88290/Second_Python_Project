from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Sequence

from .errors import NoValidVariation, UnknownReportType
from .models import Report, Token
from .ports import Image, ImageFilter, OcrEngine, PageSource, Renderer
from .registry import ReportType, all_types


@dataclass(frozen=True)
class PipelineConfig:
    max_attempts: int = 50
    min_detection_score: float = 0.3


class Pipeline:
    def __init__(
        self,
        page_source: PageSource,
        prepare: Sequence[ImageFilter],
        ocr_filters: Sequence[ImageFilter],
        ocr: OcrEngine,
        renderer: Renderer,
        config: PipelineConfig = PipelineConfig(),
    ) -> None:
        self._page_source = page_source
        self._prepare = tuple(prepare)
        self._ocr_filters = tuple(ocr_filters)
        self._ocr = ocr
        self._renderer = renderer
        self._config = config

    def run(self, pdf_bytes: bytes, seed: int) -> bytes:
        pages = [self._apply(self._prepare, page) for page in self._page_source.pages(pdf_bytes)]
        tokens = self._read_tokens(pages)
        report_type = self._detect(tokens)
        report = report_type.parser().parse(tokens, len(pages))
        varied = self._vary(report, report_type, seed)
        return self._renderer.render(varied, pages)

    @staticmethod
    def _apply(filters: Sequence[ImageFilter], image: Image) -> Image:
        for image_filter in filters:
            image = image_filter(image)
        return image

    def _read_tokens(self, pages: Sequence[Image]) -> list[Token]:
        tokens: list[Token] = []
        for index, page in enumerate(pages):
            tokens.extend(self._ocr.read(self._apply(self._ocr_filters, page), index))
        return tokens

    def _detect(self, tokens: Sequence[Token]) -> ReportType:
        scored = [(rt.detector().score(tokens), rt) for rt in all_types().values()]
        if not scored:
            raise UnknownReportType("no report types registered")
        best_score, best = max(scored, key=lambda item: item[0])
        if best_score < self._config.min_detection_score:
            raise UnknownReportType(f"best score {best_score:.2f} is below threshold")
        return best

    def _vary(self, report: Report, report_type: ReportType, seed: int) -> Report:
        rules = report_type.rules()
        recalculator = report_type.recalculator()
        invariants = report_type.invariants()
        for attempt in range(self._config.max_attempts):
            rng = random.Random(seed + attempt)
            candidate = report
            for rule in rules:
                candidate = rule.apply(candidate, rng)
            candidate = recalculator.recompute(candidate)
            if not [message for invariant in invariants for message in invariant.check(candidate)]:
                return candidate
        raise NoValidVariation(f"no valid variation after {self._config.max_attempts} attempts")