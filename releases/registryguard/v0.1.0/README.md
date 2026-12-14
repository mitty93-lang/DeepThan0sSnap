# RegistryGuard v0.1.0
RegistryGuard is an offline release gate for teams that rely on a model registry. Hand it the approved earlier registry, a candidate registry, workload requirements, and an independently recorded policy. It shows which workloads lose or gain compatible models, and blocks a rollout report when a preferred model disappears or the required backup count falls short. It checks declared metadata, not actual model behavior or hardware.

```sh
python -B registryguard.py modelledger-example.json candidate.json example-jobs.json policy.json
python -B -m unittest -q
```

The demonstration uses the original public registry example. Its hypothetical revision removes the local protocol from the recognizer and adds an illustrative voice backup; the guard reports the speech recognition regression but sees two voice candidates. The illustrative backup is not a declared real deployment. Use independently approved exact SHA-256 digests for every input and supply one policy for each workload. Each policy states a minimum candidate count and earlier compatible IDs you require to remain compatible. A baseline can already be below the proposed minimum; that fact is marked separately and does not excuse a weak candidate. Exit 0 requirements met, 1 rollout should not use this candidate, 2 invalid pins, data or policy. No network, model calls, routing or deployment.

Catalogue **DS-CAP-03-03 — Model discovery and machine-readable metadata**. Uses the released [RegistryCover](https://github.com/mitty93-lang/DeepThan0sSnap/tree/cb333d6503a165d2dff7b5d63851656e25653941/releases/registrycover/v0.1.0) compatibility engine unchanged. Python 3.10+; `python -B package.py rebuilt.zip` reproduces the archive. MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
