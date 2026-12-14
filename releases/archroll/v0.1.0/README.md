# ArchRoll v0.1.0
ArchRoll checks whether saved native SGLang evidence still covers the architecture each model needs before a runtime rollout. It compares two separately pinned evidence snapshots for a group of saved model configurations, lists architecture evidence gained or lost, and holds a quantization or custom-code declaration unless the policy separately permits those flags. It reads JSON only; no models, weights, hardware, or runtimes are started.

```sh
python -B archroll.py policy.json evidence.json candidate-partial.json --config text=text.json --config quant=quant.json
python -B -m unittest -q
```

The baseline fixture is the original scoped ArchMatch v0.5.9 evidence. The candidate example intentionally removes the Qwen2 entry from that same partial snapshot to exercise a hold; it is **not** an upstream release change. Both evidence files are partial. Missing evidence means it was not found in the supplied snapshot, not that SGLang does not support the architecture. The separate quantized example still has native architecture evidence but requests review of its additional declaration. A matching architecture is a metadata gate and cannot establish runtime behavior, performance, device support or actual quantization behavior. Use independently reviewed pins for the exact target snapshots and configuration bytes. Exit 0 baseline comparison ready under supplied declarations, 1 manual review needed, 2 invalid evidence or pins.

Catalogue **DS-CAP-07-03 — SGLang serving compatibility status**. Uses unchanged [ArchMatch](https://github.com/mitty93-lang/DeepThan0sSnap/tree/08ac4ade1262ed26749507070080d396a44671af/releases/archmatch/v0.1.0). Python 3.10+; reproduce with `python -B package.py rebuilt.zip`. MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
