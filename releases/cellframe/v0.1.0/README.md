# CellFrame v0.1.0
CellFrame turns saved OCR word boxes into a simple table using column and row lines you supply. Library and digitization teams can retrieve values from forms or receipts with a known shape, while separating low-confidence words and words that straddle cell boundaries. It never opens the original scan in its main workflow.

**DS-CAP-05-03: File parsing and OCR**, additional declared-grid extraction. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original source.

With Python 3.11+, run `python cellframe.py example.tsv grid.json`. The example reads Item/Count, Apples/42 and Pears/17 from six native OCR word records. For a new image, generate TSV with `tesseract image.png stdout --psm 6 tsv > words.tsv`, then supply ordered x/y pixel cuts, page and confidence threshold. CellFrame reads outward coordinates and only puts wholly enclosed, sufficiently confident words in cells. It is intended for one line of words per cell; it does not discover grids, join wrapped text or silently repair OCR. Exit 0 is processed without review, 1 is processed with unresolved rows, and 2 is invalid input. Review records carry TSV row numbers for tracing.

The example was qualified against actual Tesseract 5.5.0 output on the original bundled grid image; `fixture.py` optionally regenerates it with Pillow and DejaVu Sans Mono. [Native Tesseract TSV reference](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html#tsv-output). Tesseract, Pillow and font binaries are not redistributed.
