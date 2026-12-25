# PageFolio Reading Packet Studio v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · DeepThan0sSnap

DS-CAP-05-03 — File parsing and OCR: **selected local reading packet workflow** built on exact PageFolio Layout v0.4.0.

## Purpose and intended users

Teachers, editors and readers with a trusted local PageFolio evidence archive can make a small ordered reading packet from explicitly selected words across multiple documents. The original PageFolio library export contains complete sections and review notes; this extension delivers only the selected text ranges and their pinned provenance. It never includes original images, unselected words, sibling sections, or any review notes. It creates separate literal escaped HTML and exact machine-readable JSON. No live services, speech, model inference or actual user inputs were exercised; demonstration uses original fictional fixtures.

## Requirements and quickstart

Python 3.10+, Pillow for exact original parent module; for the supplied native demonstration, Poppler (pdfinfo, pdftotext, pdftoppm), Tesseract English, ReportLab and DejaVu Sans. Use ordinary local trusted inputs and updated native parsers. No accounts, network or models. Use a writable folder supporting hard links.

    python -B demo.py demo-run

This creates four synthetic sources (PDF, PNG, DOCX and PPTX), native PageFolio library and exact full export, selects the fictional DOCX words Blue cell and PNG OCR Winter Harbor in declared order, previews and explicitly exports a separate reading packet, then verifies all bytes. The selected reading result does not contain the unselected Red cell, Last paragraph or fictional review note. The native Office channel is named embedded, while OCR is ocr.

## Work with an existing PageFolio export

Use your already retained complete trusted PageFolio v0.4.0 library and the exact archive SHA-256 you independently recorded at export. Select from actual local search results, not inferred source content. The original parent search supplies the document SHA, one-based section and region, section/region pins, and zero-based start/end word positions (end exclusive).

Create a selection JSON with exact title and items fields. Each item contains exactly doc, section, section_sha256, region, region_sha256, start, end. Copy the real values from the local source search output; the demo writes a complete executable example selection.json.

    python -B reading_packet.py preview demo-run/parent.zip PARENT_SHA256 demo-run/selection.json
    python -B reading_packet.py export demo-run/parent.zip PARENT_SHA256 demo-run/selection.json CONFIRMATION another-reading.zip
    python -B reading_packet.py verify demo-run/parent.zip PARENT_SHA256 demo-run/selection.json another-reading.zip

Replace PARENT_SHA256 with the actual returned demo parent_sha256, and CONFIRMATION with the preview receipt. Inspect the selected text before exporting. Only explicit export writes a new packet. Existing destinations and symlinks are held. Reopening verifies exact bytes against the independently retained parent and selection; this is source-aware replay, not author authentication. HTML can be read locally, no links/scripts/active content or network resources.

## Data contract and verification

Bounded selection 1–32 entries, title trimmed printable 1–100 characters. Lowercase SHA-256 pins are 64 hexadecimal characters. Section integer 1–20, region positive integer, start/end integers with zero-based nonnegative start and greater exclusive end. Reject bool, overlaps/duplicates within same original region, mismatched source, stale pins, unknown/extra fields, duplicate JSON keys and range violations. The exact order of items is preserved. Selected text is native words joined by one ordinary space; no reconstructed layout or omitted originals. The parent archive must match caller SHA-256, required regular member inventory, member hashes, canonical evidence JSON and the exact original PageFolio inventory validation. The reading packet consists of packet.json, reading.html and SHA256SUMS with selected source/section/region digests, channel, path and exact selected word ranges. It contains no parent archive, notes, attachments, full source file or unselected text. Selected text may itself be sensitive; keep private until reviewed. An OCR result is native approximate text, not a certification of transcription accuracy.

Preview produces selected JSON and a confirmation digest. Changing any selected field, exact selection JSON bytes or parent archive pin changes the binding. Export checks confirmation and writes deterministic ZIP via a fresh hard-link installation; verify reads and reproduces identical bytes. No real transmission or actual print is performed. Exit 0 success; exit 2 controlled held condition. Compatible compression implementation needed for byte-exact replay.

## Native qualification and rebuild

    sha256sum -c SHA256SUMS
    python -B -m unittest -v
    python -OB -m unittest -v
    python -OB package.py rebuilt.zip

Tests exercise genuine native PageFolio imports and pinned export verification; independent expected literal selection and swapped order; unselected words/notes absent; source pin/range/bool/duplicate/stale confirmation held before writes; literal title safely escaped, altered ZIP transport and rehashed incomplete parent inventory rejected, parent symlink held. Native source label is embedded for Office (initial test expectation office corrected after actual replay). Strict packager inventory, native source/rights pins and deterministic byte-identical rebuild. No browser/device performance claim or publication.

## Rights

Exact PageFolio v0.4.0 immutable source/ZIP lineage; selected unchanged native implementation and fictional fixture modules, original canonical attribution, original NOTICE and legacy attribution preserved. See PROVENANCE.md. New code uses canonical attribution license included.
