# CanaryTally v0.1.0
Review a saved canary rollout before a human decision. For each declared observation window, CanaryTally compares the observed canary share, error rate, request count and p95 latency to your stated bounds. It distinguishes missing windows, sparse evidence and failed metrics. It reads aggregate records only and takes no deployment action.

**Catalogue:** DS-CAP-06-10, Amazon SageMaker JumpStart deployment. This is an offline evidence check for separately recorded canary rollouts. It does not query a provider, configure a deployment, generate traffic, advance phases or trigger rollback. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run `python canarytally.py example.json` using Python 3.10+. Keep the policy and measured windows in a saved JSON record; match exact region/model/version. Declared window IDs must be unique and correspond to independent saved observation windows. Provide request counts for aggregate canary and total traffic, canary errors, and the observed canary p95 in milliseconds or null for missing. The utility never recomputes a percentile from raw events. Traffic share and errors are reported in basis points (100 = 1%); fractions are exact even for repeating decimals. Declared thresholds are inclusive. Exit 0 all supplied requirements met, 1 review findings, 2 malformed or mismatched identity.

In the illustrative example, 50 of 500 requests shifts 10% of traffic and 1 error across 50 equals the declared 2% boundary, which passes. A later window exceeds its error and p95 bounds; the final planned window has no observation. This does not estimate safety, spend or live availability.

Verify with `python -B -m unittest -v` and `sha256sum -c SHA256SUMS`; rebuild with `python package.py ../rebuilt.zip`.
