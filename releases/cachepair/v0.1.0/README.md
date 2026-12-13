# CachePair v0.1.0

CachePair checks how recorded prompt-cache usage changed between two comparable runs. It pairs saved results by request ID and reports aggregate hit rates and token differences separately for each exact route, model and revision. Use it to check benchmark evidence before drawing conclusions about a cache change or passing results to a separate pricing tool.

`python3 cachepair.py before.jsonl after.jsonl`

The illustrative files have two matched requests totaling 1,000 prompt tokens per run. Aggregated hit rate moves from 45% to 70%, a 25 percentage point rise and an increase of 250 cached tokens. The result uses total hit tokens divided by total prompt tokens, not an average of per-request percentages. Ratios are exact fractions. A zero-token group has no defined rate.

Copy the capture format in the examples. Retain the same request ID across paired runs only when it refers to the same experimental case. Each record has route, model, revision, completion status, and either no usage or the three DeepSeek-format prompt count fields. Align actual experimental inputs before assigning IDs; equal token totals alone cannot establish that prompt content or cache conditions matched. Missing partners, failed runs, changed model/route, missing counters and arithmetic disagreement are excluded and reported. Exit 0 means all pairs aligned, 1 means at least one pair was excluded, and 2 means invalid input. Each input is capped at 8 MiB and 50,000 rows. The report does not include prompts or estimate charges.

This release extends DS-CAP-08-01, Token, cache and time-of-day pricing, by checking cache measurement evidence before pricing. See [DeepSeek's official cache documentation](https://api-docs.deepseek.com/guides/kv_cache/). It does not run inference or adjust the cache.

Verify with `python3 -B -m unittest -v` and `sha256sum -c SHA256SUMS`; rebuild with `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
