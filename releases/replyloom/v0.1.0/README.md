# ReplyLoom v0.1.0

**DS-CAP-03-02, Anthropic Messages API compatibility**

## About

ReplyLoom lets integration teams run an existing text Messages client against a local, open-weight model. It implements the Messages request and response shape and counts input tokens with the same model tokenizer used for generation. That gives developers a working offline endpoint for validating client behavior and token budgets. The MIT source is inspectable and runs without a paid account or external inference service.

## Verified quick start

Use Python 3.11+ on Linux x86-64. Download and extract the [llama.cpp b12977 CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz), SHA-256 `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Keep the binary beside its bundled libraries. Download the [pinned SmolLM2-135M-Instruct GGUF](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf), SHA-256 `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`.

```sh
python replyloom.py --runtime ./llama-b12977/llama-server \
  --model ./SmolLM2-135M-Instruct-Q4_K_M.gguf
```

In a second terminal:
```sh
curl http://127.0.0.1:8088/v1/messages \
  -H 'Content-Type: application/json' -H 'anthropic-version: 2023-06-01' \
  --data @message.json
curl http://127.0.0.1:8088/v1/messages/count_tokens \
  -H 'Content-Type: application/json' -H 'anthropic-version: 2023-06-01' \
  --data @count.json
```

The example answers Paris. Its returned input token count matches the count endpoint. Use client model name `replyloom` and base URL `http://127.0.0.1:8088`. Optional SDK integration: install `anthropic==0.79.0` and run `python sdk_check.py`. The dummy SDK key stays on loopback; never pass an actual provider key. Export `REPLYLOOM_RUNTIME` and `REPLYLOOM_MODEL` to absolute file paths for `python -m unittest -q`.

## Supported profile

Both endpoints accept text strings or text content blocks and an optional top-level system instruction. Use alternating user and assistant turns, ending in a user turn. Results describe completed or token-limited text generation and actual token usage. The current profile handles synchronous text only: streaming, images, tool calling and hosted model identifiers are rejected. Browser-origin requests and non-loopback hosts are rejected; the local service is not meant to be exposed beyond the machine.

Primary references: [DeepSeek Anthropic compatibility guide](https://api-docs.deepseek.com/guides/anthropic_api/) and [Anthropic Messages reference](https://platform.claude.com/docs/en/api/messages/create).

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
