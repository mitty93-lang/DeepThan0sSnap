# LayoutNote v0.1.0

Review words from an OCR scan with their line text, pixel positions and confidence flags. LayoutNote converts a local Tesseract TSV to a JSON report, so reviewers can locate doubtful words on the page rather than read unstructured text.

Run python layoutnote.py demo/native.tsv and python -m unittest -q with Python 3.10+. The included TSV was produced from the original printed-text PNG by Tesseract 5.5.0, yielding two lines and four words. To repeat recognition locally, use tesseract demo/printed.png stdout --psm 6 -l eng tsv and save its output. Tesseract and English data are needed only for new OCR, not for analyzing stored TSV. The optional fixture generator needs Pillow and a local font; no upstream font or code is bundled.

The report groups words by the engine's page, block, paragraph and line identifiers. Boxes are engine pixels, confidence flags are review aids and not calibrated error probabilities. Use --review-below to set an editorial threshold. It does not infer a different column reading order, recover tables or verify OCR text accuracy. Limit 16 MiB and 100,000 rows; malformed inputs exit 2. Reports contain recognized text, so handle them as you would the original scan. See the official [Tesseract TSV usage](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html).

**DS-CAP-05-03, File parsing and OCR**: complementary word/line layout and confidence review, independent of the original text-extraction release. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
