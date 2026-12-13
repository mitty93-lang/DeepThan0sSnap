# GapFill v0.1.0

## About

GapFill fills a gap between two pieces of text. Developers can propose a missing expression in ordinary code, and editors can complete a missing word or phrase without discarding the rest of the document. It runs a small open-weight model on a local CPU, writes to a new file only when requested, and never executes model output. The original pre-gap and post-gap bytes are preserved.

**DS-CAP-03-06: Fill-in-the-middle completion**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ and a Linux x86-64 CPU. Download these separately and verify their SHA-256:
- [llama.cpp b12977 CPU distribution](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz): `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Extract it and keep the executable beside its bundled libraries.
- [TensorBlock quantization of Qwen2.5-Coder-0.5B](https://huggingface.co/tensorblock/Qwen2.5-Coder-0.5B-GGUF/resolve/26e12109fc371ba30b72e219e73fbabff868de6a/Qwen2.5-Coder-0.5B-Q3_K_M.gguf): `ba550bff0dffde915a7c591f9ce2dcc502b39a21073dc24c30f9d408c9829cdc`.

```sh
python gapfill.py example.json --runtime ./llama-b12977/llama-completion \
  --model ./Qwen2.5-Coder-0.5B-Q3_K_M.gguf --max-tokens 8 --output proposed.py
```

The example inserts `+` and writes a new `proposed.py` while preserving the supplied prefix and suffix. It checks Python syntax without running the code. The text example inserts `Paris`. Omit `--output` to preview the middle and inspect the source and candidate digests.

## Inputs and results

Supply JSON with UTF-8 `prefix`, `suffix`, and `format` (`text` or `python`). GapFill uses non-thinking generation, pinned inputs, an output bound of 1–128 tokens and a 45-second timeout. Input context is capped at 4,096 UTF-8 bytes. It rejects reserved control markers, invalid Python syntax in Python mode, and a generation that reaches its budget before the verified end marker. A failed generation does not produce a candidate file. Review accepted candidates before using them.

Pins apply to the tested CPU runtime and checkpoint. This is an independent local implementation of the [fill-in-the-middle workflow](https://api-docs.deepseek.com/api/create-completion/), with no hosted API or account. Upstream code and weights are not included. See NOTICE for their terms. Run `GAPFILL_RUNTIME=/path/to/llama-completion GAPFILL_MODEL=/path/to/model.gguf python -m unittest -v` to replay all checks.
