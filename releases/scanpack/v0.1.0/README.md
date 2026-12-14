# ScanPack v0.1.0
ScanPack turns a batch of consistently laid-out scans into checked records ready for review or import. It extends CellFrame: extract each known grid, enforce the same headers and required fields across pages, hold questionable rows, and produce clean CSV or a readable HTML review copy. Digitization teams can separate good records from those that need human review without giving an OCR service their scans.

**DS-CAP-05-03: File parsing and OCR**, batch handoff and data validation. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original source, including the bundled CellFrame implementation.

## Try it
Use Python 3.11 or newer. Run `python scanpack.py manifest.json` for a JSON receipt, or append `--format csv` or `--format html` to export accepted rows only. This two-page sample returns the three accepted records Apples/42, Pears/17 and Plums/15; it holds Limes because Count must be an integer. It exits 1 so a batch runner can route the JSON to review (exit 0 denotes no holds, exit 2 invalid input).

For new scans, generate native TSV locally with `tesseract image.png stdout --psm 6 tsv > page.tsv`. Put each saved TSV and its CellFrame pixel grid alongside the manifest. Declare column names in exact header order and identify integer, text, and required columns. Configure confidence in the grid. Pages with uncertain headers or unmapped words are held entirely; low-confidence or structurally invalid data rows can be held alone. JSON traces each hold to a grid or TSV row without returning held cell text. CSV protects leading spreadsheet formula text; HTML escapes content. No scan upload, live network or automatic database writes occur.

Boundaries: single-line cells; 30 pages, 20 declared columns and 4 MiB of OCR text per batch. Native Tesseract 5.5.0 recreated both bundled TSV files. See [Tesseract TSV documentation](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html#tsv-output). Tesseract, Pillow and fonts are not redistributed.
