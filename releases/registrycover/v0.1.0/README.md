# RegistryCover v0.1.0

RegistryCover chooses the fewest model entries that can cover a group of applications from the metadata you supply. Teams can plan a shared model portfolio, identify applications that still have no suitable model, and see whether the decision comes down to modalities, protocol, capabilities or token limits. No model runs and no provider receives data.

`python3 registrycover.py modelledger-example.json example-jobs.json`

The example reuses the project's MIT ModelLedger registry. The two voice workflows require the listed PocketSphinx recognizer and Flite voice. Supply either a ModelLedger v1 registry or its `object: list` export, up to 2,000 entries, and 1–10 workloads. Each workload states required input and output modalities, the protocol and required capabilities, and counts for input and output tokens. Use zero token counts only when the workload has no token-capacity requirement. Positive token budgets require documented relevant limits. The declared context window is treated as input plus output.

The selected list is exact for the supplied compatibility checks, with lexicographically ordered model IDs breaking equal-sized choices. A workload receives the first such model that supports it. When complete coverage is impossible the report includes the smallest portfolio for the coverable subset, uncovered workload IDs and counts of exclusion reasons; reasons can overlap. Exit 0 means all workloads are covered, 1 means some are not, and 2 means malformed input. The result does not benchmark, procure, deploy or guarantee model behavior.

This release implements planning based on metadata under DS-CAP-03-03, Model discovery and machine-readable metadata. It consumes the catalogue project's existing [ModelLedger registry format](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/modelledger/v0.1.0). Run `python3 -B -m unittest -v`, `sha256sum -c SHA256SUMS`, and rebuild with `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
