# TierGate v0.1.0
TierGate gives a platform team a reproducible review of captured serverless and dedicated inference before they change deployments. It checks a separate pinned capture for each workload cohort. It verifies like-for-like inputs with TierCompare, compares p95 latency among paired successes, and counts all failed requests against each arm's independent failure budget. It never sends traffic or changes a route.

```sh
python -B tiergate.py policy.json --capture standard=standard.json --capture burst=burst.json
python -B -m unittest -q
```

The demonstration is illustrative: only serverless meets both declared gates. Dedicated exceeds the failure budget in the standard capture and the latency budget during the burst. These results are not measurements of Fireworks. Enter minimum paired success counts, nearest-rank p95 limit in milliseconds, and failure budget in basis points per arm (100 bps = 1%). Failures use all trials in the cohort as the denominator; p95 uses only trials successful in both arms and is unavailable when none qualify. The report deliberately avoids aggregating across easy and difficult cohorts. It does not establish routing policy, model quality, network utilization or price. Exit 0 at least one arm passes every cohort, 1 neither arm passes, 2 invalid or mismatched evidence.

Catalogue **DS-CAP-06-05 — Fireworks serverless and dedicated inference**. Includes the unchanged [published TierCompare engine](https://github.com/mitty93-lang/DeepThan0sSnap/tree/09ea946c8288ba41cbffe1a6bf5a42f2ce06bfe0/releases/tiercompare/v0.1.0). Python 3.10+, `python -B package.py rebuilt.zip` reproduces the ZIP. MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
