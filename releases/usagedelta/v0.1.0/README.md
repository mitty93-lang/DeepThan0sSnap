# UsageDelta v0.1.0
UsageDelta shows what changed when a reviewed data-eligibility snapshot is replaced. It independently checks the same pinned candidate manifest against each snapshot using UsageFence. The report separates newly held rows, older issues that remain, reasons that cleared, and unaffected rows. This helps a reviewer scope the next check without opening data or sending any training job.

    python -B usagedelta.py plan.json previous.json current.json manifest.json
    python -B -m unittest -q

The illustrative records show one newly held row, one cleared hold and two continuing holds with added reasons. The current and old total incident counts are equal even though different rows are affected. Keep the three exact input SHA-256 pins in a separated trusted review plan. The only record locations the output contains are one-based rows and split names, with no record identifiers, subjects, or content digests. “Finding cleared” means a rule no longer trips for this supplied snapshot and does not confirm fresh consent or authorize processing. The software does not read training content, mutate datasets, discover policy, or call a provider. Exit 0 no current holds, 1 review needed, 2 invalid evidence. Python 3.10+, reproduce with python -B package.py rebuilt.zip.

Catalogue **DS-CAP-08-03 — Consumer-service data collection and model-improvement use**. Includes unchanged [UsageFence](https://github.com/mitty93-lang/DeepThan0sSnap/tree/8a0c5e5d400b268f99810e0cd94bd4f0765a880e/releases/usagefence/v0.1.0). MIT; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
