# ThoughtDial v0.1.0

## About

ThoughtDial runs a prompt through a local model with an explicit thinking budget. Developers and model evaluators can compare a direct answer with a short or extended thinking run, then inspect the final answer, token usage, finish reason and latency. This makes a budget decision reproducible without sending prompts to a hosted provider. The MIT-licensed implementation and its qualification are public.

**DS-CAP-03-05: Thinking mode and reasoning-effort control.**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Download the ZIP listed in the [public release index](https://github.com/mitty93-lang/DeepThan0sSnap/blob/main/publication/index.json) and extract it. With Python 3.11+ on Linux x86-64 and the verified dependencies below:

```sh
python thought_dial.py example-prompt.txt --llama-server ./llama-b12977/llama-server --model ./Qwen3-0.6B-Q8_0.gguf --mode compare
```

The command prints three observations: off, brief and extended. In the recorded run, the local runtime returned **0, 31 and 127** re-tokenized thinking tokens at configured budgets of 0, 32 and 128. Total completion tokens were 20, 106 and 198. The direct answer identified the larger total but omitted the two requested totals; both thinking runs included them. See `example-observation.json` for the full measured response. These are results for one prompt on one pinned model, not a general accuracy result.

## Set up the local dependencies

- [llama.cpp b12977 Linux CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz), SHA-256 `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Verify, extract and leave its shared libraries beside the executable.
- [Official Qwen3-0.6B Q8_0 GGUF](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf), SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`, 639 MB. The ZIP does not redistribute dependencies. See the [Qwen model card and Apache-2.0 license](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF) and [llama.cpp's MIT license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE).

## Run on your own prompt

Use a UTF-8 file up to 12,000 bytes and 2,800 input tokens. Pick a preset with `--mode off|brief|extended`, or compare all three on the same file with `--mode compare`. `--thinking-tokens` overrides a single enabled mode with a budget of 1–512. Set `--max-output` to a total cap at least 16 tokens above the thinking budget and no more than 768. Use `--threads` to set the CPU thread count.

The CLI launches the same verified runtime with a separate local process per profile, applies the matching chat-template switch and generation budget, then stops it. The JSON contains final output, timing excluding process startup, model-reported token totals, and a count obtained by re-tokenizing the separate thinking field. That count is not the exact internal budget counter. The report does not include the raw thinking field. `finish_reason: length` identifies an answer stopped at its generation limit. Latency varies with hardware and load.

Run `python -m unittest discover -v` for the offline unit tests. Set `THOUGHTDIAL_LLAMA` and `THOUGHTDIAL_MODEL` to the pinned dependencies before rerunning for the real three-mode test. Use the [llama.cpp server reference](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) and [Qwen3 model reference](https://huggingface.co/Qwen/Qwen3-0.6B) for the original control definitions. This release implements the pinned local Qwen3 route; it does not apply these values to other protocols or model versions.
