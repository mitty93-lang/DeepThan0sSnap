# ChapterTranscript Studio v0.1.0 — DeepThan0sSnap private candidate
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Purpose
DS-CAP-05-05 local caption accessibility support: turn an authorized local plain WebVTT file into an author-organized, navigable text reading transcript. The operator defines chapter labels and exact inclusive cue ranges, explicitly accounts for omitted cues, reviews the result, and exports a pinned chapter reading copy. It neither edits nor regenerates captions, transcribes speech, processes audio, fetches music, infers identity, or runs models. Unlike Caption Review Studio (editable captions, policy, VTT/SRT handoff), the output is a static text reading companion with ordered sections, cue identifiers and original timing labels; unlike PageFolio ReadingPacket, the input is a local WebVTT file and the author assigns contiguous caption chapters, not document/OCR regions. No claim of provider parity or accessibility certification.

## Run
Python 3.10+ and standard library. Extract into writable local directory. Local-only operation, no accounts or network:
```
python -B studio.py inspect EXAMPLE.vtt EXAMPLE.json
python -B studio.py export EXAMPLE.vtt EXAMPLE.json 6c6fec710ed6b6013f6d6b779948c5a6cdac0ffce2efe1d45622f957c2f8057d chapter-copy.zip
python -B studio.py verify EXAMPLE.vtt EXAMPLE.json 6c6fec710ed6b6013f6d6b779948c5a6cdac0ffce2efe1d45622f957c2f8057d chapter-copy.zip
```
For your own authorized VTT, compute exact file SHA-256 (e.g. sha256sum saved.vtt or Get-FileHash saved.vtt), author a JSON plan, and copy the review_pin from inspect. Open reading.html locally in the exported ZIP, or use transcript.txt. The selected transcript has chapter navigation and exact source cue labels. The original VTT and plan are never modified. Verification uses separately retained VTT and plan plus the trusted review pin; exact packet bytes must match. This is consistency, not signature or proof of spoken content.

## Inputs and authored plan
Plain UTF-8 WebVTT (optional BOM, LF/CRLF, <=2 MiB) with WEBVTT header followed by blank line, optional numeric cue identifiers, plain timing arrow and one/two literal lines. Original exact native parser assigns cue-1, cue-2 etc in source order. Times have mm:ss.mmm or hh:mm:ss.mmm, below100 hours; positive duration; markup, settings, unsupported blocks and controls rejected. Angle brackets can be authored as entities to preserve literal text. Cues must not overlap or be out of order; organize only after fixing invalid timing in source. No automatic timing repair. Limits1–1,000 cues, each1–2 lines of up to400 codepoints.

Plan strict UTF-8 JSON <=64 KiB, exactly schema,title,source_sha256,chapters,omitted. Schema deepthan0ssnap.chaptertranscript.v1. title and chapter title each trimmed printable1–100 characters, no hidden controls. Source pin64 lowercase hex matching exact VTT bytes. Chapters1–32; each exact id,title,first,last; unique id lowercase ASCII letter then lowercase letters/digits/hyphens1–32. first/last are inclusive one-based cue positions; ascending chapter ranges, no overlap. Omitted is exact list of one-based cue positions, no duplicates. Every source cue belongs to exactly one declared chapter or omitted list. No automatically inferred speaker, topic, title, group or timing.
```json
{
  "schema":"deepthan0ssnap.chaptertranscript.v1",
  "title":"Fictional session",
  "source_sha256":"REPLACE_WITH_EXACT_SAVED_VTT_SHA256",
  "chapters":[{"id":"first","title":"Part one","first":1,"last":2}],
  "omitted":[3]
}
```
This plan expects exactly three cues; replace the placeholder with actual pin. The supplied five-cue EXAMPLE assigns cue1–2 and cue4–5 to two chapters, explicitly omits cue3. Omitted content is not copied into the output; only its positional number is recorded. This is a selected copy, not an anonymization or privacy mechanism. Keep sensitive sources and outputs under your own local controls, use owned or authorized material and do not share content without permission.

## Report and packet
Inspect report schema deepthan0ssnap.chaptertranscript.v1.report; credit,title,source_sha256,plan_sha256,source_cues,selected_cues,omitted_cues,chapters,review_pin. Each chapter id,title,first,last,start_ms,end_ms,cues; each cue id,start_ms,end_ms,lines (literal decoded caption text in original order). The review pin hashes canonical report JSON before adding that pin. Reading HTML has static navigation, chapter headings, cue anchors and escaped text; no media player, scripts, CSS resources, remote links or real viewer claims. Transcript text displays titles, exact formatted time labels and separate cue lines. Packet contains plan.json (exact original), chapter-map.json (report), reading.html, transcript.txt, receipt.json, SHA256SUMS (five payload pins); no copied complete original VTT, omitted caption text, audio or source file path. Receipt includes schema,credit,source_sha256,plan_sha256,review_pin,reading_sha256,transcript_sha256.

Regular local non-symlink inputs/packet; fresh .zip output never overwrites. Shared 8 MiB packet bound before creation. Export/verify return SHA-256 on stdout; inspect report JSON; exit0 success,2 invalid, stale or mismatch. Re-run inspect after input edits; keep original source, plan, pin and output separately; do not re-pin unexpected changes. Same Python/ZIP compression implementation recommended for byte-exact replay.

## Qualification and rights
Catalogue: [exact original DS-CAP-05-05 snapshot](https://github.com/mitty93-lang/DeepThan0sSnap/blob/182e4a56d3dfe503c0f11118d8b33040ed5d9bb3/releases/intake/v0.1.0/snapshot-v1.0.0.json) at commit 182e4a56d3dfe503c0f11118d8b33040ed5d9bb3, file blob 158e1a4c3b054f928731d7390048ec6cca2449e0. These are distinct Git object types.

Five native tests with assertions enabled, 88 independent explicit chapter/omission partitions over five cues including unique navigational targets; literal entity escaping and omitted-text absence, BOM/CRLF and exact millisecond labels, invalid overlaps/ranges/pins, actual CLI export/replay/no overwrite/stale and altered archive holds. Exact source function blocks from CaptionReview and CaptionDelivery pure timing functions, original MIT and NOTICE and canonical attribution retained. See PROVENANCE.md. All fixtures original fictional text; no audio or source music.
