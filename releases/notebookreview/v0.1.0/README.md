# Notebook Review Workspace v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · DeepThan0sSnap**  
DS-CAP-04-02 — Desktop and local-file agent workflows

A complete offline notebook-narrative review workflow. Explicitly select Markdown cells from a locally saved notebook, retain their exact text in versioned local records, review changes by stable cell identity, search the latest selected narrative, add cell-bound annotations, and create a deliberate digest-confirmed reading-copy handoff. Recipients get only the selected inert HTML and JSON manifest rather than executable notebooks or unchosen content.

This integrates the prior source-complete NotebookScrub, NotebookLeaf and DocEnvelope projects, adding a persistent revision and annotation ledger, comparison and retrieval, review selection, approval, and independently verified handoff. PageFolio Layout is a separate existing document parsing/OCR product; this workspace addresses editable notebook narrative revision and handoff, not general document parsing.

## Requirements

Python 3.11+, standard library and local filesystem supporting SQLite and hard links. No model, kernel, notebook application, web service or external provider account is required. No notebook code is executed. Outputs, attachments, execution metadata and unselected text are never retained in the new database or archive. Explicitly chosen Markdown text and review notes may themselves contain sensitive information, so review before sharing; the software does not anonymize content or identify confidential material.

## Full workflow

Unpack the archive and run the supplied fictional demo:

```sh
python -B demo.py demo-run
```

The demo generates two ordinary local notebooks with original fictional narrative, imports chosen cells in revision order, records a local note, compares revisions, searches text and creates a verified reading ZIP. The demo output is a local directory.

To operate your own notebook workspace, compute the source file's exact SHA-256, then explicitly name the stable Markdown cell IDs to retain:

```sh
python -B notebook_review.py --db review.sqlite init
python -B notebook_review.py --db review.sqlite add workshop 1 "My workshop" notes-v1.ipynb SOURCE_SHA256 overview steps
python -B notebook_review.py --db review.sqlite list
python -B notebook_review.py --db review.sqlite read workshop 1
python -B notebook_review.py --db review.sqlite search "chosen phrase"
python -B notebook_review.py --db review.sqlite add workshop 2 "My workshop" notes-v2.ipynb NEW_SOURCE_SHA256 steps overview next
python -B notebook_review.py --db review.sqlite compare workshop 1 2
```

Each revision stores the source digest and only its explicitly selected narrative cells, in the declared selection order. The comparison identifies added, removed, moved, changed and unchanged cells by stable ID. The positions refer to the **selected cell order**, not an inferred full-source notebook order. A cell may be both moved and changed. The literal case-insensitive substring search covers only latest selected revisions and returns the cell text and exact pin.

Review the retained cell and copy its SHA-256, then add an annotation:

```sh
python -B notebook_review.py --db review.sqlite note workshop 1 overview CELL_SHA256 "Check the wording"
python -B notebook_review.py --db review.sqlite verify
```

Annotations belong to a specific revision and cell byte digest. A later revision does not carry or silently reassign its prior notes.

## Explicit recipient handoff

Create `selection.json`:

```json
[
  {"name":"workshop","revision":1,"cells":["overview","steps"],"include_notes":true}
]
```

The selected revision can deliberately be historical. Each such selection may independently include or exclude its matching notes. Preview reveals the actual chosen text, optional annotations, source and revision hashes, and a confirmation digest:

```sh
python -B notebook_review.py --db review.sqlite preview selection.json
python -B notebook_review.py --db review.sqlite export selection.json CONFIRMATION_FROM_PREVIEW reading.zip
python -B notebook_review.py --db review.sqlite verify-export reading.zip ARCHIVE_SHA256_FROM_EXPORT
```

If the selected content or included notes change, the old confirmation fails. Changes to an unselected notebook or unselected note do not alter the selected handoff. Existing exports cannot be overwritten. The package exposes only its listed selected narrative and selected notes (in MANIFEST.json) together with the original NotebookLeaf escaped, script-free HTML reading copy for each selected revision. The HTML is literal Markdown, with normalized line endings as in the original reader; the manifest preserves the selected text's exact original newline bytes. It does not fetch links, render attachments or execute code.

The format is a DocEnvelope ZIP: ENVELOPE.json pins every readable member; documents/MANIFEST.json binds the selected narrative and notes; documents/reading contains HTML. Verification first checks the exact whole-archive digest, all listed archive member digests, canonical manifest, notes and cell digests, and regenerates HTML independently from the retained selected text. Notes have workspace-global IDs 1 through 2,048. Export verification requires unique IDs across selected documents, strictly ascending IDs within each document, at most 2,048 total notes, and a canonical manifest no larger than 3 MiB. Gaps in selected IDs are allowed because unselected notes are deliberately omitted. Multiple revisions of the same exact notebook name are supported, but aliases with conflicting ASCII case are rejected across the whole archive, matching the local workspace identity rule. It does not reconstruct excluded source contents or authenticate the original author: the source and full local revision digests are provenance references, not independently recoverable from a selected subset. Compare the expected archive digest via a trusted independent channel when authenticity matters.

## Data model and boundaries

- Inputs: Notebook format 4 with stable unique IDs, valid Markdown source, and bounded ordinary local JSON. Exact NotebookScrub removes metadata, outputs, execution counters and attachment data in memory; unresolved Markdown attachments are refused. NotebookLeaf validates selection and generates inert escaped HTML.
- Durable local SQLite: transactionally validated canonical revision bodies and per-cell text pins; case-insensitive collision prevention for notebook names, contiguous immutable revision order, explicitly pinned cell notes, inventory hash covering all retained revisions and notes.
- The workspace retains only the selected Markdown and the explicit local review notes. It does not retain raw source notebook bytes, code, generated outputs, attachment payloads, hidden metadata or unselected narrative. The source notebook itself is never overwritten.
- Whole workspace verification detects deletion, inconsistent revisions, cell or note corruption, dangling citations and mismatched inventory. The inventory digest is not a signature or an authentication mechanism, and cannot detect a fully coherent malicious rewrite of all data and hashes. Keep the unencrypted database private and retain independent backups.
- Limit: 16 MiB source notebook, 3,000 cells on reviewed input, 50 selected narrative cells per revision, 50,000 characters per cell, 250 KiB selected text per revision, 256 retained revisions, 2,048 notes, 16 revisions per handoff and 3 MiB manifest. IDs use a portable ASCII subset. No screenshots, biometric or personal datasets, executable package transport, or live agent/file-system monitoring.
- A recorded handoff is a local file production action, not transmission or proof of a recipient's acceptance. No proprietary model or provider feature parity is claimed.

## Qualification

```sh
python -B -m unittest -v test_review
python -B demo.py another-demo
sha256sum -c SHA256SUMS
python -B package_release.py ../rebuild.zip
```

Sixteen new native tests exercise actual independent CLI processes, revision comparison and movement, persistent narrative-only input, exact handoff approval and re-verification, unselected note exclusion, deterministic ZIP output, stale selection/digest, bad IDs, code-cell refusal, attachment reference rejection, inventory deletion and note modification, no overwrite, escaping, rehashed altered HTML refusal, rehashed cross-document duplicate note IDs, descending note order and out-of-range note ID rejection, rehashed oversized manifest and excess total note bounds, and rehashed casefold aliases across two distinct notebook revisions. Independent 100 labeled order comparisons validate the diff classification. The fictional fixtures and deliberate marker strings demonstrate that excluded material is absent from both database and export. Original code and MIT rights are retained under upstream.

## Provenance

Exact catalogue DS-CAP-04-02 — Desktop and local-file agent workflows. See PROVENANCE.md for the pinned canonical catalogue and original source Git blobs. New material LicenseRef-NULLIFY-Attribution-1.0; prior MIT license grants intact. This is an original software addition to the DeepThan0sSnap catalogue, not a hosted-provider claim.


## CLI errors and recovery

Every invocation prints creator attribution on stderr. Successful operations emit one JSON result on stdout and exit 0. Malformed input, missing workspace, incorrect digest, expired preview, duplicate identity, existing output, inventory mismatch, or verifier failure exits 2 with a readable error on stderr and no successful JSON result. The `--db` parameter is required for every command, including the independent archive verifier; the latter does not read or initialize that database. Use an initialized workspace for all workspace operations.

- If add refuses a wrong source digest, recompute SHA-256 for the actual unchanged local notebook, inspect the selected IDs, and retry. Revision numbers start at 1 and increase by one; do not overwrite a previous revision.
- If preview or note fails, inspect `list` and `read` for the exact notebook name (case sensitive), revision, cell ID and pin. Use only retained Markdown cells.
- If export rejects its confirmation, rerun `preview`, inspect the new selected content and notes, and use the new confirmation deliberately. Choose a new output path if one exists.
- If verification refuses an archive or local inventory, preserve that file separately and compare against an independently retained backup or previously trusted digest. Verification does not rewrite damaged inputs or restore missing history.
