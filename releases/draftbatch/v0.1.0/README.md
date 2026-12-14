# DraftBatch v0.1.0
When several reviews finish while document owners keep editing, DraftBatch checks whether all approved changes still fit and packages only the exact set a reviewer approved. It runs the existing DraftMerge line-based merge offline on each pinned original/reviewed/current triplet. The report records hashes and conflict ranges instead of document text. Any conflicted item blocks the whole export, leaving inputs unchanged.

1. Run `python -B draftbatch.py plan.json .` against the bundled example. Both the new draft wording and independent changes survive in the two documents.
2. Review the proposed change and resulting hashes. For private work, use the existing DraftMerge CLI per document in a separate scratch copy to review actual merged wording; capture the approved plan SHA-256 and all output SHA-256 values independently. The included example approval applies only to the bundled example.
3. Run `python -B draftbatch.py plan.json . --approval approval-example.json --output-zip reviewed-output.zip`. The program recalculates the pinned batch and creates one new ZIP, without overwriting an existing path. Before replacing any working document, read the proposed output in context.

Use a trusted input directory, 1–24 triplets, flat UTF-8 .txt or .md input names, and the same newline and BOM rules as DraftMerge. Digests are content integrity controls, not reviewer authentication. Exit 0 checked/created, 1 there was a conflict and no export was written, 2 validation failed. Python 3.10+. Verify using `python -B -m unittest -q` and `python -B package.py rebuilt.zip`.

Catalogue **DS-CAP-04-02 — Desktop and local-file agent workflows**. Bundles [DraftMerge](https://github.com/mitty93-lang/DeepThan0sSnap/tree/5082742b188572679eb887c0093a99e3b7a5c2ed/releases/draftmerge/v0.1.0) unchanged under MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
