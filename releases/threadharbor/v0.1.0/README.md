# ThreadHarbor v0.1.0

**Catalogue: DS-CAP-02-01, Consumer chat across web and mobile.**

## About

ThreadHarbor is a private browser chat for people who want to ask questions, continue a conversation, or include a short text document without opening a hosted AI account. It ships its own responsive interface and connects only to a model running on the same computer. The open source lets users inspect where their messages are handled. The tested build supports desktop and phone-sized browser layouts; it is not a native mobile application or a cross-device sync service.

## Verified quick start

Use Python 3.11+ on Linux x86-64. Download the [llama.cpp b12977 CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz) and extract it. Archive SHA-256: `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Keep its binaries and libraries in the same folder. Download the [pinned SmolLM2-135M-Instruct GGUF](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf). Model SHA-256: `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`.

```sh
python harbor.py --runtime ./llama-b12977/llama-server \
  --model ./SmolLM2-135M-Instruct-Q4_K_M.gguf
```

Open the printed address, normally `http://127.0.0.1:8090`, on that computer. Type a question or attach a UTF-8 plain-text file of up to 2,000 bytes before choosing Send. Responses and history stay in the current browser profile. Reload to resume; use Clear conversation to remove that browser copy. Private browsing or browser storage settings affect persistence. The provider-independent local model is pinned and its files are checked at start.

## What the release covers

Local chat, small text attachments, durable browser storage, and a responsive layout. The server binds to loopback only and does not serve other devices. Images, native Android/iOS apps, accounts and cross-device synchronization are outside the implementation. HTML in uploaded text is displayed literally. Model inputs and outputs are not executed.

For qualification, install `playwright==1.62.0`, obtain a Chromium-compatible executable, and set `HARBOR_CHROME`, `HARBOR_RUNTIME` and `HARBOR_MODEL` to the respective absolute files. Run `python -m unittest -q`. This release replayed the real UI and model at desktop and 390-pixel touch viewports in Chrome for Testing 159.0.8154.59.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
