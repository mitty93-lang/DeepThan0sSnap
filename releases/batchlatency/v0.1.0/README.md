# BatchLatency v0.1.0

Compare two saved serving benchmark exports without starting or querying a server. The tool requires matching fixture IDs and identical input/output token counts before comparing first-token and inter-token latency. It reports nearest-rank p50 and p95 in integer microseconds and optionally allows a declared percentage increase on either p95 measurement.

```sh
python batchlatency.py before.json after.json
python batchlatency.py before.json tail.json
```

Python 3.11+ standard library. Use a JSON array of records with `id`, `input_tokens`, `output_tokens`, `ttft_us` and `itl_us` (one interval per token emitted after the first). This is a portable local schema, not a direct parser for every vLLM benchmark format. Inter-token percentiles pool individual intervals, so longer outputs carry more weight. No inter-token samples means those metrics are reported as unmeasured. Exit 0 passes the p95 guard, exit 1 reports tail regression, and exit 2 rejects mismatched or malformed inputs without a report. The supplied timing records are original analytic fixtures, not real performance claims; the slow-tail scenario improves the first-token median but regresses both p95s.

Verify with `python -m unittest -v`; rebuild with `python package.py ../BatchLatency.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
