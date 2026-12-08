from __future__ import annotations

from typing import Any, Sequence

from PIL import Image

from ...core.models import AttendanceRow, Box, DayKind, Report
from ...core.ports import Image as PageImage
from ...core.values import (
    format_clock,
    format_hours,
    format_money,
    format_short_hours,
    hours_to_minutes,
    normalize_decimal,
    parse_clock,
)
from .geometry import CellGeometry
from .painter import CellPainter
from .pdf import pages_to_pdf

_COMMA_DEPTH = 0.2


def _resolve(row: AttendanceRow, field: str) -> int | None:
    if "." in field:
        attribute, key = field.split(".", 1)
        return getattr(row, attribute).get(key)
    return getattr(row, field)


def _format(kind: str, value: int, places: int) -> str:
    if kind == "clock":
        return format_clock(value)
    if kind == "clock_short":
        return format_clock(value, pad_hours=False)
    if kind == "hours":
        return format_hours(value, places)
    if kind == "short_hours":
        return format_short_hours(value, places)
    if kind == "count":
        return str(value)
    if kind == "money":
        return format_money(value)
    raise ValueError(f"unknown format: {kind}")


def _already_shows(kind: str, text: str, value: int, places: int) -> bool:
    if kind in ("clock", "clock_short"):
        return parse_clock(text) == value
    if kind == "count":
        return text.strip() == str(value)
    number = normalize_decimal(text, places if kind == "hours" else None)
    if number is None:
        return False
    if kind == "money":
        return int((number * 100).to_integral_value()) == value
    return hours_to_minutes(number) == value


class OverlayRenderer:
    def __init__(
        self,
        specs: dict[str, dict[str, Any]],
        painter: CellPainter | None = None,
        dpi: int = 300,
    ) -> None:
        self._specs = specs
        self._painter = painter if painter is not None else CellPainter()
        self._dpi = dpi

    def render(self, report: Report, source_pages: Sequence[PageImage]) -> bytes:
        spec = self._specs[report.kind]
        columns = spec["render"]["columns"]
        geometry = CellGeometry(columns)
        geometry.fit(report)
        images = [Image.fromarray(page) for page in source_pages]
        for row in report.rows:
            if row.kind is DayKind.WORK:
                self._redraw_row(row, spec, images, geometry)
        self._redraw_summary(report, spec, images, geometry)
        return pages_to_pdf(images, self._dpi)

    def _redraw_row(
        self,
        row: AttendanceRow,
        spec: dict[str, Any],
        images: list[Image.Image],
        geometry: CellGeometry,
    ) -> None:
        places = spec["decimal_places"]
        margin = spec["render"].get("margin", 2)
        bold = spec["render"].get("bold", False)
        for name, rule in spec["render"]["columns"].items():
            cell = row.cells.get(name)
            minutes = _resolve(row, rule["field"])
            if cell is None or minutes is None:
                continue
            if _already_shows(rule["format"], cell.text, minutes, places):
                continue
            text = _format(rule["format"], minutes, places)
            self._painter.restyle(images[cell.page], geometry.box_for(row, name), text, "center", margin, bold)

    def _redraw_summary(
        self,
        report: Report,
        spec: dict[str, Any],
        images: list[Image.Image],
        geometry: CellGeometry,
    ) -> None:
        summary = spec["summary"]
        places = spec["decimal_places"]
        for key, rule in summary["cells"].items():
            cell = report.summary_cells.get(key)
            value = report.totals.get(rule["total"]) if rule["total"] else None
            if cell is None or value is None:
                continue
            if _already_shows(rule["format"], cell.text, value, places):
                continue
            height = geometry.typical_height()
            baseline = cell.box.y1 - (round(_COMMA_DEPTH * height) if "," in cell.text else 0)
            box = Box(cell.box.x0, baseline - height, cell.box.x1, baseline)
            text = _format(rule["format"], value, places)
            self._painter.restyle(
                images[cell.page],
                box,
                text,
                summary.get("align", "right"),
                summary.get("margin", 1),
                spec["render"].get("bold", False),
            )