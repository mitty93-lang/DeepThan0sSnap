# DraftMerge v0.1.0

DraftMerge combines an edited copy you reviewed with a current copy someone changed separately, using the original text as a common base. It writes a separate output only when the line edits can coexist. Use it to carry reviewed wording into a document that changed while you were reviewing it.

`python3 draftmerge.py base.txt reviewed.txt current.txt merged.txt`

The example keeps the reviewed wording “Use two cards” and the independently edited Friday reminder. Supply three UTF-8 plain-text or Markdown files, all with the same LF/CRLF convention and BOM policy, up to 128 KiB and 1,000 lines each. The output path must not exist. Hashes and half-open, zero-based base line ranges appear in the JSON receipt instead of document contents.

The merge compares text line by line. It coalesces identical edits, stops on different overlapping edits and competing insertions at the same gap, and calls out repeated neighboring context when both copies changed. An insertion exactly at a replaced region's edge is ordered at that boundary. Exit 0 means a separate merged copy was written, 1 means review is needed and no copy was written, and 2 means invalid input or an unavailable output path. Nonoverlapping line edits can still change meaning together; read the merged copy before adopting it.

This is original additional coverage for DS-CAP-04-02, Desktop and local-file agent workflows. [DraftAnchor](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/draft-anchor/v0.1.0) separately generates a reviewed draft. DraftMerge never contacts a model or executes text.

Verify using `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild using `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
