# OCRScore v0.1.0
Measure word-level OCR errors against a reviewed page transcription. OCRScore accepts saved native Tesseract TSV and a JSON map from decimal page numbers to reference strings, and reports counts and rates without echoing page text. It complements LayoutNote’s word locations, CellFrame’s extraction and PageLedger’s revision checks. It does not run OCR, parse the source document, or contact a provider.

**Catalogue:** DS-CAP-05-03, File parsing and OCR. This is offline OCR accuracy evaluation. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run `python ocrscore.py native.tsv reference.json` using Python 3.10+. It compares native word indices in ordered page/block/paragraph/line/word order. Both inputs are NFC-normalized, casefolded and split on whitespace; punctuation remains material. Word error rate is insertion + deletion + substitution count divided by paired reference word count and can exceed 1. Equally short alignments choose the lexicographically smallest tuple (cost, substitutions, deletions, insertions), so the component counts are reproducible. Unpaired pages are reported separately; an undefined rate is null. Exit 0 full pairing with no edits, 1 review, 2 input invalid. Input limits: 2 MB each, 1,000 words per page. Smaller input subsets are practical when many pages are very dense.

The unchanged [native fixture](https://github.com/mitty93-lang/DeepThan0sSnap/blob/162606c7099699df9754fe68609245f22ae49560/releases/layoutnote/v0.1.0/demo/native.tsv) came from LayoutNote’s actual Tesseract 5.5.0 run on its original printed-text sample. The four-word reference transcribes the same original text separately. All four match in the frozen capture, and the controlled one-word substitution yields 25% word error. This small fixture is not a general OCR benchmark.

Verify `python -B -m unittest -v` and `sha256sum -c SHA256SUMS`; rebuild with `python package.py ../rebuilt.zip`.
