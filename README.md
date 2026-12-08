# attendance-synth

Reads a scanned attendance report (PDF), detects its type, and produces a new PDF
that looks like the original but carries a plausible variation of the data:
clock-in and clock-out times change, row totals, monthly totals and pay are
recomputed from the new values.

## Install

Requirements: Python 3.11+, Tesseract OCR with the Hebrew language pack (`heb`).

```
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

On Windows install Tesseract from the UB Mannheim build and tick "Hebrew" under
"Additional language data". The default path `C:\Program Files\Tesseract-OCR` is detected
automatically.

## Run

```
python -m attendance_synth samples/dev/a_r_9.pdf out/a_r_9_new.pdf --seed 1
```

The same input and the same seed always give a byte-identical output.
Options: `--seed N`, `--dpi N` (default 300).

## Tests

```
pytest
```

Unit tests need nothing else. Integration tests run the whole pipeline on every PDF
under `samples/` and are skipped when Tesseract is missing.

## Architecture

```
PDF -> pages -> prepare (gray, denoise, deskew) -> remove table lines -> OCR (heb+eng, eng)
    -> detect type -> parse -> Report model -> variation rules -> recalculation
    -> invariants -> render over the scan -> PDF
```

| Layer | Responsibility |
|---|---|
| `core/models` | domain model, all times in whole minutes |
| `core/ports` | interfaces (`Protocol`) for every stage |
| `core/variation` | generic rules and invariants, configured per report type |
| `core/pipeline.py` | orchestration only, knows no report type |
| `core/registry.py` | report types register themselves |
| `infra/` | PyMuPDF, Tesseract, OpenCV, Pillow implementations |
| `report_types/<name>/` | detector, parser, rules, recalculation, invariants, `spec.json` |

### Adding a report type

1. Create `report_types/<name>/` with `parser.py`, `detector.py`, `recalc.py`,
   `rules.py`, `invariants.py`, `config.py`, `spec.json` and `__init__.py`
   (copy the registration from an existing type).
2. Nothing else changes: types are discovered automatically.

Layout, formats, limits and rendering rules live in `spec.json`, not in code.

## Key decisions

- **Deterministic**: a local `random.Random(seed)`, fixed PDF timestamps.
- **Whole minutes**: no rounding errors in sums. Hours and pay are formatted only when rendering.
- **Cross-checks**: exit minus entry must equal the row total, rate buckets must add up.
  Misread values are repaired from the remaining evidence and flagged `needs_review`.
- **OCR input**: grayscale with table rules removed morphologically, no adaptive
  threshold. Binarization turned thin table lines into fragments that corrupted words.
- **Two OCR passes**: Hebrew+English for text, English-only for digits.
- **Rendering**: only changed cells are erased and redrawn, using the original
  font weight, size, baseline and per-row drift. Sums are recomputed from the rows.
- **Fail loudly**: a parse that cannot be validated raises an error instead of
  producing an inconsistent report.

## Known limitations

- Quality depends on the OCR engine. Thresholds were tuned on four sample scans and may
  need adjustment for other scanners.
- Type A assumes a 12-word row, type B assumes one table row per calendar day.
- Only times change. Names, dates, holidays and the "bonus" and "trips" fields are kept.
- The output is an image PDF without a text layer.
- Fonts: Arial (or Liberation Sans / DejaVu Sans as fallback).
- `Binarize` is available as an optional filter but unused by default.