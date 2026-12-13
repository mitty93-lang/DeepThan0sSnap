# TierCompare v0.1.0

Compare two local measurement files combined into one JSON capture from equivalent Fireworks serverless and dedicated workloads. TierCompare matches each case to the same model snapshot and request digest, lists failures separately, and computes like-for-like latency and observed token rates for requests that succeeded in both arms.

```sh
python tiercompare.py example.json
python -m unittest -q
```

Python 3.10+, standard library only. Supply arm lists with identical case IDs and matching SHA-256 declarations for model snapshot and request content. Write measured durations in whole milliseconds and token counts for successful rows. Lower p50/p95 does not prove higher model quality. The p50 and p95 use nearest rank; pooled tokens per second divide total returned tokens by summed elapsed time, not end-to-end concurrent throughput. It refuses mismatched cases rather than quietly dropping them.

The example is illustrative and does not measure Fireworks itself: two matched successes and one fault, serverless/dedicated p95 320/240 ms. Exit 0 means all cases succeeded in both captured arms; exit 1 returns a report with failures; exit 2 means broken input or noncomparable captures. Limit 8 MiB and up to 10,000 cases per arm. The tool uses no API keys or model bytes and makes no network calls. Capture identity is supplied by the operator and does not independently authenticate a provider. Fireworks describes [serverless and dedicated deployments](https://docs.fireworks.ai/) as different inference options.

**DS-CAP-06-05, Fireworks serverless and dedicated inference**: initial offline matched measurement comparison. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
