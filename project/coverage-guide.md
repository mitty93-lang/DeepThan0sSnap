# Reading DeepThan0sSnap coverage

DeepThan0sSnap uses the supplied catalogue as a build queue for free, open-source implementations of AI capabilities. A capability entry identifies the work; a release receipt identifies what people can run and what was verified. The catalogue’s market and provider references are not evidence of implementation.

At the December 15, 2026 alignment review, [coverage v0.1.125](../publication/coverage-v0.1.125.json) had 126 qualifying records across all 39 capability IDs in the [canonical catalogue snapshot](../releases/intake/v0.1.0/snapshot-v1.0.0.json): 39 initial records and 87 additional records. The coverage states neither count nor certify full capability or provider parity.

## What a release proves

| Evidence | Meaning | Examples |
| --- | --- | --- |
| Verified end-to-end local workflow | A user can complete the stated task through the shipped entry point. The evidence covers the tested input, model, runtime and output, not every variation in the market catalogue. | [ChromaLens v0.1.0](https://github.com/mitty93-lang/DeepThan0sSnap/tree/657e6f3348f030e61fe79f09d6eeffabb25a5c02/releases/chromalens/v0.1.0) ran a pinned open vision model on three original color questions. [ThreadHarbor v0.1.0](https://github.com/mitty93-lang/DeepThan0sSnap/tree/e82c9892b480dadb67f3e30e7936662fa9fa0b93/releases/threadharbor/v0.1.0) ran local text chat in desktop and phone-sized browsers; it did not support image chat or native mobile apps. |
| Supporting stage | A release can complete its own useful task without implementing the full AI capability it supports. | [VisionReview v0.1.0](https://github.com/mitty93-lang/DeepThan0sSnap/tree/e9ebd2b5d1daeb540a13bcd38d7725618af51fa3/releases/visionreview/v0.1.0) compared saved vision answers against a reviewed reference; its altered candidate was a test fixture, not a second inference run. [PixelLocate v0.1.0](https://github.com/mitty93-lang/DeepThan0sSnap/tree/3679c3fd56664dc717e5bc522d30058c70ba8687/releases/pixellocate/v0.1.0) recovered source-resolution crops from supplied boxes; it did not predict the boxes. |
| Provider parity | Local proof or a shared catalogue ID does not establish equivalence to a provider’s models, deployed routes, performance, platform features or policies. | Report parity only for a named behavior under a comparable, independently verified protocol. Provider-route receipts and offline planners are not proof of a managed service deployment. |

## Next integration acceptance: local multimodal chat

Connect pinned native image-and-text inference to the responsive local chat workflow. The checkpoint, vision projector and runtime must have documented reuse terms and exact hashes. Use original or openly reusable fixtures, keep declared image orientation, and record exact image, question, and inference artifact identifiers in the case receipt.

- Freeze a rights-cleared set of 24 manually reviewed image-question pairs before the acceptance run. Include image-swapped controls with the same question and different correct answers. Record fixture provenance, acceptable answers, exact per-case outcomes, and paired-image results.
- Run actual inference through the packaged entry point. Exercise the desktop browser and a 390 px viewport with a fresh session, using the real local runtime. Distinguish failures, truncation and wrong answers; do not substitute saved or mocked answers. Report observed accuracy by case and viewport.
- Show that bad artifact hashes and unsupported or corrupt images prevent inference, while a valid file produces a result. Record a negative case showing that media does not leave the local machine. Package the verified scope, tests, checksums and immutable evidence before claiming completion.

This is a documented next step, not a shipped feature, cycle credit, or an expansion of existing coverage records.

Project direction: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
