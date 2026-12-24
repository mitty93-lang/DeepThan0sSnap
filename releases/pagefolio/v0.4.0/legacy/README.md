# PageFolio 0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

An offline document-review workflow: index already-embedded PDF text, search across documents, select a page and literal phrase, record a local note, and export a standalone HTML review. Original PDFs are untouched. Use Python 3 and installed Poppler pdftotext. Trusted PDFs only.

    python -B pagefolio.py --db review.sqlite add guide.pdf --sha256 PDF_SHA256 --title "Guide"
    python -B pagefolio.py --db review.sqlite search "chosen phrase"
    python -B pagefolio.py --db review.sqlite note DOCUMENT_SHA256 1 "chosen phrase" "Check this against the release."
    python -B pagefolio.py --db review.sqlite list
    python -B pagefolio.py --db review.sqlite export review.html
    python -B check.py

Catalogue DS-CAP-05-03 File parsing and OCR, scoped to embedded PDF text. Combines the prior DS native PDF phrase-locator approach (literal phrase/page evidence) with the public NoteAnchor linked-document export workflow (standalone local HTML), using newly written integrated code. Comparator: https://www.zotero.org/support/pdf_reader documents an established PDF-to-note workflow with page-linked annotations. This build implements local search, page/phrase-grounded notes, SQLite persistence and portable HTML. It does not implement Zotero database integration, rich annotation, synchronization, page links when originals are absent, embedded PDF annotations, OCR, AI, or catalogue-wide parity. First 100 pages only; no external requests. The database and HTML contain chosen local content, so handle them accordingly.

## PageFolio local application 0.2.0

Run `python -B folio.py --db library.sqlite` and open the printed localhost port in your browser. Import trusted local PDF/image paths with their exact SHA-256. PDF pages use embedded text or actual English Tesseract OCR when no embedded words exist. Search exact word sequences, select a page-bound region, save notes, reopen your SQLite library, and export JSON/CSV. The original 0.1 CLI stays separate; no database migration is claimed. The browser server only binds loopback; keep it private. Do not expose the port. Up to 20 PDF pages, PNG/JPEG up to 4,000 px, 8 MiB input. No mixed OCR on pages already containing embedded words, layout/figure parsing, document Q&A, Word/PPT or language packs beyond installed English. OCR outputs can be wrong.

Named offering DS-OFF-05-01, DeepSeek File Parsing official docs: https://api-docs.deepseek.com/guides/document_parsing/ describes file parsing for PDF, documents and images and rich layout recognition; this local product implements PDF/image text extraction and OCR, library/search/region notes and export. It does not implement the provider Files API or model Q&A/rich layouts. Test `python -B app_check.py` exercises actual native tools and locally served forms, not visual browser rendering or market-wide parity.

## PageFolio 0.3.0

The local web app accepts DOCX/PPTX in addition to existing PDF and raster imports. Native bounded ZIP/XML parsing keeps DOCX logical paragraphs (no physical pagination) and PPTX presentation order, text shapes and supported shape bounds. It refuses external relationships, macro-capable archives, embedded objects and unsafe paths; it does not render complex Office formatting or figures. PDF pages now retain separately tagged embedded and actual English OCR channels, including mixed pages. Exact phrase evidence Q&A returns cited excerpts and source-region data or explicit unsupported status. This is extractive search only, not generated or semantic Q&A. Run `python -B office_check.py` for native synthetic end-to-end. Official DeepSeek document parsing reference: https://api-docs.deepseek.com/guides/document_parsing/. Scope is text-first local PDF, images, DOCX and PPTX; no cloud Files API, rich figure recognition, full layout fidelity, or model answer generation.
