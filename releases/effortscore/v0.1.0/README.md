# EffortScore v0.1.0
EffortScore compares saved measurements for reasoning-effort settings and names the lowest-output preset that met the operator's quality, latency and token budgets on the same cases. It helps a model operator choose a setting after evaluation instead of relying on a speed description or first trial. It uses identifiers, numeric outcomes and already-approved pass marks only. It never reads prompts or reasoning, runs models or reconfigures deployments.

**DS-CAP-03-05: Thinking mode and reasoning-effort control.** Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT original source.

With Python 3.11+, run `python effortscore.py example.json`. The illustrative four-case fixture selects `brief` (4 passes, p95 980 ms, mean 80 output tokens). Exactly the same case IDs must appear once in each declared setting. The result uses nearest-rank p95 and exact arithmetic for mean as well as the quality floor. Among eligible settings, choose smallest mean output, then lowest p95, then highest pass count, then the setting name. There is no statistical generalization from the example. Exit 1 indicates no profile meets all submitted limits, 2 invalid input.

Related primary reference: [llama.cpp server](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md). Run your chosen local workload separately; map the name to the setting defined by your actual model runtime.
