# Caption Review Studio v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC · DeepThan0sSnap**  
DS-CAP-05-05 — Speech-to-text and text-to-speech APIs (offline caption review support)

A complete local caption editorial workspace for already saved captions or timestamped transcription words. Import pinned WebVTT or CueForge-compatible word timing JSON, inspect cue timing and reading-quality issues, prepare explicit edits, approve the exact revised state, maintain revision history, and produce a verified WebVTT/SRT delivery package with audit and provenance.

It integrates the unchanged prior CueForge timing renderer and CaptionDelivery timing parser, and adapts the prior caption-quality checks to an explicitly declared timeline extent. It does not generate speech, transcribe audio, fetch or reconstruct recordings, verify spoken words against sound, infer identity, or operate on private datasets. The fixtures are original fictional caption text and declared times only. PageFolio (document parsing) and Notebook Review (notebook narrative) are separate prior catalog products.

## Quick start

Python 3.10+ and standard library. Use a regular writable local filesystem supporting SQLite and hard links. FFprobe is optional for daily work and required for the supplied subtitle-packet interoperability test. No network service or installed speech model is required.

Extract the archive and run the complete original fictional fixture:

```sh
python -B demo.py demo-run
```

The example starts with a 500 ms caption that is held for short duration and reading rate. It explicitly revises it to 1,600 ms, retains the second cue, verifies the newly acceptable revision, and creates a portable ZIP with both subtitle formats.

## Import

An existing plain WebVTT must contain numeric optional cue IDs, plain timing lines and one/two text lines. It accepts LF or CRLF and UTF-8. It rejects cue settings, inline markup, empty text, extra unsupported blocks and invalid times. The tool assigns stable local cue IDs (cue-1, cue-2, …) in source order. Literal escaped text is decoded to plain text.

Alternatively, provide a saved word timing JSON in the previous CueForge shape:

```json
{"words":[
  {"word":"Harbor","start_seconds":0,"end_seconds":0.5},
  {"word":"notes.","start_seconds":0.6,"end_seconds":1.6}
]}
```

The original CueForge native implementation rounds seconds to milliseconds and groups timed words into captions. It does not execute speech processing.

Create a policy JSON describing the intended timeline:

```json
{
  "extent_ms":7000,
  "min_duration_ms":1000,
  "max_duration_ms":4000,
  "max_chars_per_second":25,
  "max_chars_per_line":32
}
```

Use the actual SHA-256 of your authorized saved caption or timing file. The extent is a declared reference length, not a claim that a real audio stream matches it.

```sh
python -B caption_review.py --db captions.sqlite init "Workshop captions" vtt saved.vtt SOURCE_SHA256 policy.json
python -B caption_review.py --db captions.sqlite read
```

Use `words` instead of `vtt` for word timing JSON. The database is newly created, and original source files remain unchanged. The initial revision can contain quality holds so the operator can repair them.

## Explicit editing

The read command returns a current revision SHA, revision number and complete cue JSON. Create an edit file using the exact current base revision and SHA and the complete intended replacement cue list:

```json
{
  "base_revision":1,
  "base_sha256":"COPY_CURRENT_REVISION_SHA256",
  "cues":[
    {"id":"cue-1","start_ms":0,"end_ms":1600,"lines":["Workshop notes."]},
    {"id":"cue-2","start_ms":2000,"end_ms":3500,"lines":["Read <literal> text."]}
  ]
}
```

Stable cue IDs permit insertion, deletion, text and timing edits while preserving intentional identity. Preview shows the exact candidate plus evaluated quality flags. It creates no revision. Approve requires the digest from that preview, and any change of base or candidate invalidates the previous binding:

```sh
python -B caption_review.py --db captions.sqlite preview edit.json
python -B caption_review.py --db captions.sqlite approve edit.json PREVIEW_CONFIRMATION
python -B caption_review.py --db captions.sqlite history
python -B caption_review.py --db captions.sqlite verify
```

An approved review revision can still contain quality issues for further editing. Approval records a local version; it does not certify accessibility or publish the captions.

## Quality review and exact delivery

The audit reports per-cue duration, Unicode code-point count, and flags for out-of-order/overlap, past declared extent, too short/long, reading rate, and line length. Reading rate is exact integer comparison of characters × 1000 against limit × duration, without rounded threshold ambiguity. Space characters within lines count; line breaks do not. This is an editorial rule set, not a universal accessibility standard.

```sh
python -B caption_review.py --db captions.sqlite delivery-preview
python -B caption_review.py --db captions.sqlite export DELIVERY_CONFIRMATION delivery.zip
python -B caption_review.py --db captions.sqlite verify-export delivery.zip ARCHIVE_SHA256
```

Export requires a current revision that passes every selected policy rule, and the exact digest from delivery-preview. Existing output is never overwritten. The ZIP contains captions.vtt, captions.srt, receipt.json, and SHA256SUMS. The receipt carries the original source digest, declared policy, final revision and exact audit. Both subtitle formats use escaped literal text instead of executable markup; exact cue timing is retained in milliseconds. The verifier checks the caller-pinned full ZIP, exact regular unencrypted text members, strict receipt schema, revision-body digest, independently reproduced policy audit and regenerated subtitle bytes and checksum members. It then re-encodes the canonical deterministic ZIP and requires exact transport bytes, refusing arbitrary prefixes, trailers, comments, special-file entries, or alternate repacking. Verification expects the canonical producer encoding (in particular, a compatible ZIP/deflate implementation); if cross-runtime compression differs, verify with the original producer runtime. The text subtitles remain portable. The verifier does not extract arbitrary paths. It does not reconstruct omitted earlier revision contents or source data. Treat the source and parent digests as provenance references, not proof of omitted content or author identity. Separate media synchronization and viewer testing remain outside the text-only qualification.

## Local integrity, privacy and bounds

A frozen input source/title/policy receipt and canonical revision chain are persisted in SQLite. A workspace-wide inventory digest covers all retained revisions. Every operation validates exact historical records, contiguous revision and parent digest before reading or writing. A change or deletion holds the operation. SHA-256 and canonical records detect inconsistent retained data but are not signatures or evidence against a fully coherent malicious rewrite of data and hashes. Keep the unencrypted database and exported words local unless you deliberately choose to share them; maintain separate trusted backups.

Limits: 2 MiB source, 1–1,000 cues, 1–128 revisions, 1–2 lines of up to 400 printable code points per cue, timeline below 100 hours. No plugin scripts or automatic remote resource retrieval. The actual source media extent and its relationship to spoken content are not inferred from the caption source.

CLI success prints one JSON result to stdout with creator credit to stderr and exits 0; malformed input, held output, stale confirmation, missing state, bad digest and existing export paths exit 2 without a success result. Reopen read/preview to resolve stale base or approval; choose a new output filename rather than overwriting. For inventory corruption, preserve the damaged file and compare with the separate backup.

## Qualification

```sh
python -B -m unittest -v test_caption
python -B demo.py fresh-demo
sha256sum -c SHA256SUMS
python -B package_release.py ../rebuild.zip
```

Fifteen native tests cover original fictional saved WebVTT and word timing JSON, explicit revision flow, initially held cue, stale and wrong approval, overlap and out-of-extent holds, duplicate IDs, strict times, historical deletion and rehash tampering, deterministic export/no overwrite, rehashed altered caption and forged audit rejection, rehashed symlink/special/directory and opaque ZIP prefix/trailer/comment rejection, and FFprobe reading both exported text subtitle formats independently. An exact independent integer oracle evaluates 36 combinations of timing and length. FFprobe verifies the two subtitle packet times and durations; no sound is generated or rendered.

## License and catalogue provenance

See PROVENANCE.md. The prior MIT source and notices of CueForge and CaptionDelivery are byte-exact under upstream. New first-party material uses LicenseRef-NULLIFY-Attribution-1.0. This is a distinct local supporting workflow for DS-CAP-05-05, not an STT/TTS engine or provider-wide feature parity claim.
