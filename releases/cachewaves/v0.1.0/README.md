# CacheWaves v0.1.0
CacheWaves groups saved model-request counts into separate cache-budgeted staging waves. It turns the existing PageBudget math into a practical deployment-review handoff: reserve output tokens, honor maximum concurrent request counts, check each proposed group independently, and explain which inputs cannot be included. No prompts or model weights are needed.

**DS-CAP-07-02: vLLM serving support**, offline dense KV capacity planning. Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original source, including the same-creator PageBudget engine.

Run `python cachewaves.py example.json` in Python 3.11+, or add `--csv` for handoff. The illustrative 524,288-byte cache supports four pages; four requests are planned across three waves. A fifth exceeds the configured 128-token context and is held for review. Set a dense KV layout, explicitly allocated cache bytes, saved prompt/output counts and limits. Greedy first fit descending by required pages is deterministic and feasible under this model, not a minimum-wave solver. Each modeled wave starts with an empty cache. Actual vLLM scheduling, performance, runtime overhead, padding, quantization, shared prefixes and hybrid attention are separate. Exit 1 reports held requests; exit 2 invalid input.

Source: [vLLM dense KV cache specification](https://docs.vllm.ai/en/v0.34.0/api/vllm/v1/kv_cache_interface/). No network, GPU, model or provider action occurs.
