# DeepThan0sSnap Document Text and OCR v0.1.0

**Catalogue entry: DS-CAP-05-03 — File parsing and OCR.**

## About

Turn a PDF, scan or Office file into text you can search or pass into a document workflow. The tool reads an existing PDF text layer, falls back to local OCR on scanned pages, and extracts text from Word, spreadsheet and presentation files. It preserves a reference to the input file and the page, sheet, slide or document unit that produced each result. Use it to turn scanned records into searchable text or build a local ingestion pipeline without uploading documents. Publishing the full implementation makes that pipeline inspectable and reusable.

## Quick start

Extract the release. Install Python 3.11+, the package in `requirements.txt`, and local Poppler and Tesseract tools. For Ubuntu/Debian, the operating-system packages are `poppler-utils`, `tesseract-ocr` and `tesseract-ocr-eng`. On other systems, put `pdfinfo`, `pdftotext`, `pdftoppm` and `tesseract` on PATH and install the language data you need.

```sh
python -m pip install -r requirements.txt
python examples.py sample-inputs
python docparse.py sample-inputs/native.pdf sample-inputs/scan.pdf sample-inputs/word.docx --format jsonl
```

Expect three records: native text reading `NATIVE SAMPLE TEXT`, OCR text reading `SCAN SAMPLE TEXT`, and Word body text. Output goes to stdout; the launch credit and errors go to stderr. The example generator never overwrites an existing directory.

## Supported input and output

- **PDF:** one record per page. Default `--ocr auto` uses OCR only when the text layer has no letters or digits. Use `--ocr always` for a scanned page that also contains a digital heading, or `--ocr never` to take only the existing PDF text layer.
- **PNG, JPEG, TIFF:** OCR from local images, including each frame of a TIFF. A file must match its declared format. Supply installed languages with `--lang eng` or `--lang eng+deu`.
- **DOCX, PPTX, XLSX:** extract body paragraphs, slide text in presentation order, and worksheet cell values with their coordinates. Formulas are not evaluated; a cached display value may be present. The tool does not resolve external links, run macros, or OCR embedded Office images. It does not preserve visual layout, charts, comments, notes or merged table structure.
- **Provenance and batch behavior:** JSON keeps one object per input with SHA-256 and size. JSONL repeats the document identity on each page, slide, worksheet or document record. Each record shows the method and whether text was produced. Invalid input exits 2 and prints no partial report.

The workflow accepts up to 20 named files, at most 64 MiB each, 50 units per file by default (up to 100), and 16 MiB of text across a batch. OCR accuracy depends on image condition and language. CSV, legacy Office formats, encrypted files, hosted API parity, and layout reconstruction are outside this release's verified coverage. This is initial functional coverage for DS-CAP-05-03, not completion of every vendor-specific feature.

## Verification and rights

Run `python -m unittest discover -v` with the dependencies installed. Cite [Tesseract usage](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html), [Poppler](https://poppler.freedesktop.org/) and [ECMA-376](https://ecma-international.org/publications-and-standards/standards/ecma-376/) for the local dependencies and file formats. The [catalogue evidence](https://api-docs.deepseek.com/news/news261113/) informed the problem scope; no DeepSeek service, proprietary code or weights are used.

Framework and project direction: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** Original code: MIT. Third-party packages are installed separately under their own terms.
