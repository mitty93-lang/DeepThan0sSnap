# VisionReview v0.1.0
VisionReview checks whether a saved vision-answer batch still matches a small human-reviewed answer set before someone treats those answers as labels. It verifies exact capture digests and each expected image digest, counts changed answers separately from truncated or missing results and reports version IDs instead of echoing answers. No image, runtime, account or model is loaded.

    python -B visionreview.py policy.json baseline.jsonl candidate-example.jsonl
    python -B -m unittest -q

The baseline is the original three saved outputs from the published ChromaLens release. The candidate is a deliberately edited test fixture, not a new inference run or a benchmark result. It retains one accepted variant, changes one answer and marks one output truncated; the report goes from 3/3 accepted to 1/3. The exact-match rules normalize Unicode NFC, case, and whitespace, not semantics or punctuation. Use independently reviewed variants for fixed questions and compare capture bytes produced under the same case plan. Legacy saved rows do not contain question digests; this audit cannot prove the same question was submitted. It is a narrow metadata and exact-label check, not a general visual accuracy or reliability score. Exit 0 candidate matches every declared case, 1 review flags, 2 invalid evidence. Python 3.10+; rebuild with python -B package.py rebuilt.zip.

Catalogue **DS-CAP-01-02 — Native text and image input**, downstream of [ChromaLens](https://github.com/mitty93-lang/DeepThan0sSnap/tree/4119267bf603b13eee1a6e98448bd73e1b9b8f4c/releases/chromalens/v0.1.0). MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
