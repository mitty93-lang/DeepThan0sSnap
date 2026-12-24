# PageFolio Layout 0.4.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · DeepThan0sSnap**  
DS-CAP-05-03 — File parsing and OCR

A complete offline structured-document evidence library. Import trusted PDFs, PNG/JPEG images, DOCX and PPTX; retain exact source-file SHA-256, native parser version, page/slide/logical-section provenance, layout regions and OCR confidence; retrieve complete pages, locate exact phrases within one region, attach region-pinned notes and export a standalone HTML/JSON evidence package.

This edition advances the prior PageFolio 0.3.0 local application by preserving block/line and logical Office structure rather than treating all page text as one sequence. Both prior native entry points and test fixtures are included in `legacy/`, unchanged. The new Layout CLI operates its own SQLite database schema version 2; use a new database rather than treating it as a migration of the previous library. Databases lacking the complete ingestion-time inventory are rejected; reimport original trusted files into a new database rather than inferring missing historical counts.

## Requirements

Python 3.10+, Pillow, Poppler executables `pdfinfo`, `pdftotext`, `pdftoppm`, and Tesseract with the English language data installed. The supplied test/demo fixtures additionally need ReportLab and DejaVu Sans. No network service, cloud account, proprietary model or model weights are included or required.

The native parsers process untrusted binary formats; use trusted local inputs only and keep your system libraries updated. No Office application, macros, external relationship resolution, embedded-object execution, link fetching, or model inference is performed. The SQLite database and evidence exports contain chosen local text; keep them private.

## Complete workflow

Extract the ZIP. Compute the exact SHA-256 for each source file using your local checksum tool; examples below assume that digest is copied from your own source file.

```sh
python -B layout.py --db library.sqlite add document.pdf SOURCE_SHA256 "My document"
python -B layout.py --db library.sqlite list
python -B layout.py --db library.sqlite page SOURCE_SHA256 1
python -B layout.py --db library.sqlite search "chosen phrase"
python -B layout.py --db library.sqlite search "chosen phrase" --channel embedded
python -B layout.py --db library.sqlite search "chosen phrase" --channel ocr
```

The search result identifies a source digest, section, region number, stable region digest, zero-based inclusive start and exclusive end offsets, exact word text and geometric bounds (where available). Regions remain channel-specific. An empty search result means the exact phrase was not found in a retained region.

Copy that result's document SHA, section number, region number, region SHA, start and end into the review command:

```sh
python -B layout.py --db library.sqlite note DOC_SHA 1 REGION REGION_SHA START END "Review the cited phrase"
python -B layout.py --db library.sqlite notes
python -B layout.py --db library.sqlite verify
python -B layout.py --db library.sqlite export review.zip
python -B layout.py --db library.sqlite verify-export review.zip EXPORT_SHA256_FROM_RESULT
```

Unpack `review.zip` to inspect `review.html` in a browser and retain `evidence.json` for machine-readable evidence. The ZIP includes its own SHA256SUMS manifest. The verifier checks the caller-pinned exact whole archive, required member digests, source/section/region structure, note citation binding and completeness against the included exact inventory. The HTML contains no executable scripts or external resources. The whole archive is explicit transfer material; the app never sends it.

At ingestion the app stores a separate canonical complete inventory of document metadata, ordered section SHA-256 pins, expected section and region counts and ordered region SHA-256 pins. Each explicit note transaction records the ordered note inventory and exact note digest. Reads and mutations compare the current complete document/section/note set to that last committed inventory and reject omitted, orphaned, rearranged or altered records. The app verifies the prior inventory before resealing any authorized addition. The receipt uses ordinary hashes, not signatures: a person who can deliberately rewrite the whole database and recalculate all pins can fabricate a replacement; keep a trusted external backup or expected export hash. Export captures one coherent SQLite backup snapshot, validates the inventory, includes it with its digest in the evidence JSON schema pagefolio.layout.v2, then produces deterministic files. Existing export files are never overwritten. A hash binds bytes and detects accidental mismatches; it is not a signature, author identity or guarantee that an OCR interpretation is correct.

## Layout contracts

- **PDF:** Each physical page has Poppler flow, block and line regions from native `pdftotext -bbox-layout` and separate Tesseract OCR block/paragraph/line regions from a rendered page. Mixed pages retain both without inferred alignment or silent deduplication. The result records actual Poppler and Tesseract versions. Words carry normalized page-relative boxes. Scanned text is approximate OCR, not original embedded text.
- **PNG/JPEG:** Tesseract image OCR line regions, native confidence and normalized bounds. Single raster image only.
- **DOCX:** Logical document (not physical pagination). Ordinary main-body paragraphs and direct table cell paragraphs retain body, row, cell and paragraph identity. Explicit tab/break separators are retained as word boundaries. Nested tables, floating objects, headers/footers and visual layout are not reconstructed.
- **PPTX:** Actual presentation order; text shape paragraphs with normalized unrotated top-level shape bounds where supported. Grouped, transformed or unavailable shape bounds remain unknown. No rendering or reconstruction of figures, animation, transitions or complex formatting.

Exact matching is case-insensitive Unicode word sequence matching within one region, not fuzzy or semantic match. The scanner never joins across regions, OCR/embedded channels, table cells or separate slide shapes. This prevents false cross-column and neighboring-cell phrases, but intentionally leaves wrapped-line searches unmatched unless the phrase resides in one region. Confidence is the parser's word-level OCR output and does not establish correctness. Page/region digests include the source pin and extraction provenance.

Limits: 32 documents, 8 MiB input, at most 20 physical PDF pages or slides, single raster dimensions up to 4,000 pixels, 5,000 regions and 40,000 words per document, bounded OOXML members and ZIP expansion. Additional XML validation accepts UTF-8 only, holds DTD/entity declarations and case-colliding member names, and the prior parser checks macro-capable and external relationships. Full document format coverage, native provider-based Q&A, arbitrary rich figures, OCR of all languages or a guarantee of safe malicious documents is not claimed.

## Native tests and demonstration

```sh
python -B -m unittest -v test_layout
python -B demo.py demo-run
cd legacy
sha256sum -c SHA256SUMS.legacy
python -B check.py
python -B app_check.py
python -B office_check.py
cd ..
sha256sum -c SHA256SUMS
python -B package_release.py ../rebuild.zip
```

The original fictional native test inputs exercise a real two-page mixed embedded/scanned PDF, PNG, ordinary DOCX table/paragraphs, and PPTX whose internal slide numbering differs from presentation order. The actual CLI imports them, retrieves six sections, verifies exact OCR and embedded phrase instances, rejects region crossings and malformed Office sources, records a pinned review note, preserves source identity, checks persistent SQLite corruption detection including partial or complete section removal, orphan sections, modified metadata, missing inventory, omitted or altered notes, missing-schema compatibility and stale-inventory altered export and produces deterministic HTML/JSON evidence ZIPs. A separate exact matcher oracle covers 248 enumerated word-sequence and phrase cases.

The generated HTML report is browser-readable; the evidence qualification is native CLI and local HTTP regression, not visual browser rendering or provider model accuracy. The previous browser application remains runnable as documented in its exact legacy README.

## Catalogue and source

Canonical DeepThan0sSnap README (pinned): https://github.com/mitty93-lang/DeepThan0sSnap/blob/81c974b0aa8ad97de7a02fde99ca939b329222ec/README.md — DS-CAP-05-03 File parsing and OCR. Existing document-OCR v0.1.0, NoteAnchor and related products remain unchanged. The prior PageFolio 0.3.0 candidate is the actual local source for this extension; no native hosted-model parity is represented. Official provider document-parsing feature reference: https://api-docs.deepseek.com/guides/document_parsing/.

See PROVENANCE.md, NOTICE and LICENSE-SYNTHICSOFT-ATTRIBUTION. New first-party material and prior source attribution preserved.

For canonical repository compatibility, the prior checksum manifest retains its exact bytes as legacy/SHA256SUMS.legacy, listed and checked by the root SHA256SUMS. All unchanged original source payloads match that archived manifest.
