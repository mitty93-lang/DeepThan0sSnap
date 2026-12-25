# PageFolio Concordance Desk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · DeepThan0sSnap

DS-CAP-05-03 File parsing and OCR. A local evidence comparison desk for teachers, editors and document readers: compare a declared list of phrases across two or more explicitly selected documents from a trusted source-verified PageFolio export. Unlike the earlier Reading Packet Studio, which extracts individually selected ranges in one ordered list, the Concordance Desk produces a complete document-by-phrase matrix including explicit zero and no-channel cells, with each match attributed to native source, section, region and word range. It searches only the declared embedded and/or OCR channels. Exact contiguous native word sequence, casefolded and whitespace-split; no fuzzy match, no cross-region phrase reconstruction, no inference, no guarantee of physical-source absence. OCR is approximate.

## Install and start

Python 3.10+, Pillow, for native demo Poppler (pdfinfo, pdftotext, pdftoppm), Tesseract English, ReportLab, DejaVu Sans. No account/network/model. Writable local directory with hard links for fresh export. Use trusted local files, current installed parsers.

    python -B demo.py example-run

Native sample creates a fictional PDF (mixed embedded and scanned), PNG, DOCX and PPTX, imports all four with exact hash through original PageFolio, then builds a 4x4 matrix, previews, explicitly exports and verifies it. Expected independent literal counts: Winter Harbor on PDF and PNG; Blue cell on DOCX; First slide on PPTX; all other phrase/source cells zero. Original sample notes never included. It creates query.json and source parent.zip plus concordance.zip. Use only the latter when a recipient needs the selected phrase evidence.

## Existing local export

Create or use a trusted exact PageFolio v0.4.0 full export and retain its independent SHA-256. Use native search/inventory to identify exact source SHA-256 values. The example query.json is executable. Shape:

    {"title":"Classroom evidence matrix","documents":["<first source SHA256>","<second source SHA256>"],"phrases":["Winter Harbor","Blue cell"],"channels":["embedded","ocr"]}

Title printable, trimmed 1–100 characters; 2–12 distinct lowercase exact source pins; 1–12 distinct casefolded/whitespace-normalized phrases, each 1–80 printable characters, at most 8 words; channel list nonempty and exact selections embedded and/or ocr. No duplicate or additional JSON keys; unknown document/channel, malformed pin and normalized duplicate phrase fail closed. A source with no selected-channel region has explicit no_selected_channel_regions status, which differs from no_match_in_selected_regions. Max 256 matches per cell and 2,048 total; narrow query if held.

    python -B concordance.py preview example-run/parent.zip PARENT_SHA256 example-run/query.json
    python -B concordance.py export example-run/parent.zip PARENT_SHA256 example-run/query.json CONFIRMATION new-evidence.zip
    python -B concordance.py verify example-run/parent.zip PARENT_SHA256 example-run/query.json new-evidence.zip

Replace PARENT_SHA256 with demo parent_sha256 and CONFIRMATION with the preview digest. Preview prints every matrix cell and exact pinned matches. Inspect before explicit export. Existing files never overwritten; regular local input and exact original parent manifest/inventory checked. A modified request or parent changes the confirmation. Verify reconstructs and compares the identical deterministic ZIP bytes, not author identity. Exit 0 success; exit 2 controlled hold. Data channels reflect original PageFolio parser names.

## Output and privacy

JSON schema pagefolio.concordance.v1 contains ordered documents, phrases, chosen channels, doc-major cells and all matches with full pins, exact native phrase text, zero-based exclusive-end word offsets. concordance.html presents phrase rows/document columns with semantic headers and exact source citation evidence; inert literal HTML (no links/scripts/network). Required two-file SHA256SUMS. Counts are integer occurrences per native region, overlapping occurrences counted as original native search; a phrase in two separate channels may occur twice. No source images, unselected words, review notes, external sends or actual printing. Documents/titles/selected phrase text can be sensitive, so keep exports private unless separately reviewed. No automatic approval or model claims.

## Qualification and rebuild

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -OB -m unittest -v
    python -OB package.py rebuilt.zip

Native original parser fixture imports and independent 16-cell literal reference, channel-only zero/no-channel distinction, document order, no cross-region joins, casefold, normalized duplicate/unknown pins/invalid values, literal HTML, explicit confirmation/stale/occupied output, exact replay/altered archive and deterministic rebuild. Read PROVENANCE.md for original rights and exact source lineage; all source dependencies are included with exact attribution, original NOTICE and manifest. No third-party model/assets packaged. No real browser/desktop/touch or OCR accuracy cohort claim.
