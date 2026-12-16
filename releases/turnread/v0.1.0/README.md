# TurnRead v0.1.0: Orientation-aware local scan OCR

DS-CAP-05-03 File parsing and OCR. Read a local single-page printed English PNG or JPEG. TurnRead runs installed local Tesseract on four right-angle orientations, ranks alphanumeric recognition confidence, sends uncertain pages to manual review, and emits extracted text, selected corrective turn, and the original source hash. It never modifies an input. This is distinct from existing Document OCR automatic text-layer fallback, which does not automatically choose right-angle scan orientation on a raster input. It is not a handwriting recognizer or arbitrary deskew tool.

    python turnread.py fixtures/original-1.png
    python qualify.py

Requires Python, Pillow, installed English Tesseract and standard system fonts only for fixture regeneration. The original synthetic printed signs are test fixtures, not claims about historical document accuracy. Tesseract's word-confidence is a heuristic, not calibrated probability. The separate upright-only baseline uses the same OCR engine and every fixture unchanged. No model, binaries, fonts, or third-party documents are redistributed. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Ordered batch with partial recovery

Run python turnpack.py fixtures/original-0.png fixtures/original-1.png to preserve page order, original source hashes and per-page corrected orientation. If a corrupt or review-only image sits between readable pages, the process retains its ordinal and the surrounding results, emits a complete JSON report, and exits 1. Duplicate input basenames are rejected before OCR. Run python qualify_batch.py for the intact and recoverable-failure paths.

## Passive OCR review

Write the batch JSON even when a corrupt page returns partial exit 1, then run python review.py batch.json review.html. The standalone report preserves page order and emphasizes unreadable pages. Text and filenames are escaped, and no script or remote resource is included. Existing review files are not overwritten. The GovInfo qualification uses cropped and rotated rasterizations from U.S. House Document 110-50, [official government text](https://www.govinfo.gov/app/details/CDOC-110hdoc50), PDF physical pages 5 and 7. This is a United States government text, not copied proprietary material. The fixture is a rasterized typeset excerpt, not a claim about a historical physical scan. See GOVINFO-FROZEN and govinfo-results.json for independent phrases and exact results.

The offline HTML report retains each successfully decoded source raster’s SHA-256, independently matched against bytes in the qualification fixture. A malformed digest in a modified receipt fails before report creation; the receipt is not a signature and does not authenticate an outside publisher. Both predeclared GovInfo rotations and all four phrases were recovered, compared with zero of four phrases by the same engine without correction. This is a bounded English printed-text workflow with explicit manual-review status, not full-document OCR accuracy.
