# PageBudget v0.1.0

Estimate whether a group of local text requests fits a specified vLLM key/value cache budget. Request authors can reserve the expected number of output tokens and see whether the budget runs out or an individual request exceeds the context limit.

```sh
python pagebudget.py example.json
python -m unittest -q
```

Python 3.10+, standard library only. Exit 0 says all supplied requests fit the stated assumptions. Exit 1 emits a report with at least one rejected request. Exit 2 means malformed input. The illustrative workload provides 524,288 cache bytes, admits two requests and rejects two (one for cache budget and one for context length).

The input describes a single device with the same dense, full-attention K/V layout at every layer. Set actual layers, local KV heads, K/V dimensions, dtype, page token count, context limit and available cache bytes; use only bytes allocated to the cache, not total GPU memory. Prompts and output reservations use exact counts provided by the caller. Each page uses layers × heads × (key size + value size) × element width × block tokens bytes, following [vLLM's dense cache specification](https://docs.vllm.ai/en/v0.34.0/api/vllm/v1/kv_cache_interface/). Each request reserves enough whole pages for its prompt and output. Admission is sequential in input order; rejected requests consume no pages.

This reports a modeled byte budget, not runtime capacity. No GPU, remote access, model weights or vLLM server are needed or exercised. Payload calculation excludes model parameters, CUDA/runtime overhead, padding, quantized storage metadata, KV reuse, sliding-window or hybrid attention, and parallel sharding. It does not model vLLM scheduling, serving performance, or actual device allocation.

Initial offline coverage for **DS-CAP-07-02, vLLM serving support**. Credit: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
