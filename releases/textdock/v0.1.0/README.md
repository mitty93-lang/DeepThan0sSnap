# TextDock v0.1.0

## About

TextDock runs a small model on your machine and accepts two familiar HTTP request formats. Developers can test a client against local inference, switch between message and response shapes, and keep prompts on the machine. The local server owns no inference API account and implements no tool execution.

**DS-CAP-03-01: OpenAI-format chat and Responses APIs**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ and Linux x86-64. Get the separately distributed [llama.cpp CPU build b12977](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz) and the [pinned SmolLM2-135M-Instruct GGUF](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf). Keep the runtime beside its packaged libraries. Verify the CPU distribution archive SHA-256 is `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`; TextDock verifies the executable and model bytes at startup. The model SHA-256 is `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`.

```sh
python localhost_text.py --runtime ./llama-b12977/llama-completion \
  --model ./SmolLM2-135M-Instruct-Q4_K_M.gguf --port 8772
```

In another local terminal:

```sh
curl --fail -H 'Content-Type: application/json' --data-binary @chat.json \
  http://127.0.0.1:8772/v1/chat/completions
curl --fail -H 'Content-Type: application/json' --data-binary @responses.json \
  http://127.0.0.1:8772/v1/responses
```

Both examples return `Hello!`: one in `choices[0].message.content`, the other in the first output message's text item.

## Supported protocol subset

- The service accepts `textdock-smollm2` as its model ID. Chat takes plain text `messages` and optional `max_tokens`; Responses takes string `input` or the same plain message list and optional `max_output_tokens`. Supports optional system text and alternating user and assistant messages ending with the user.
- Responses use the appropriate object and output schema. Completed and token-limit outcomes are distinct. This version serves synchronous text; tools, streaming, media, token-usage fields and server-side conversation storage are outside this interface.
- The API binds to IPv4 loopback and accepts direct local clients only. It enforces a 32 KiB body, 4 KiB rendered prompt, 128-output-token cap and 40-second inference timeout. Temporary prompt files are private and removed after inference. The service does not log requests. Do not expose it through a public proxy.

Run `TEXTDOCK_RUNTIME=/path/to/llama-completion TEXTDOCK_MODEL=/path/to/model.gguf python -m unittest -v`. The [Chat Completions](https://api-docs.deepseek.com/api/create-chat-completion/) and [Responses](https://api-docs.deepseek.com/api/create-response/) references informed the independent local API subset. Original code: MIT; the runtime and SmolLM2 weights are installed separately under their own terms.
