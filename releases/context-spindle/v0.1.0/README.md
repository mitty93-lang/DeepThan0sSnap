# ContextSpindle v0.1.0

## About

ContextSpindle answers questions over a long local text document and reports how many input tokens actually reached the model. It gives model deployers and document teams a way to reserve space for an answer and catch silent truncation before relying on a document result. The MIT-licensed implementation and example are public so teams can reproduce the token accounting and inspect the exact document workflow.

**DS-CAP-01-03: Long-context inference.**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Download the release ZIP from the [public release index](https://github.com/mitty93-lang/DeepThan0sSnap/blob/main/publication/index.json), then extract it. The tested setup uses Linux x86-64, Python 3.11 or later, and the pinned local dependencies below.

```sh
python example_document.py example-long.txt
python context_spindle.py example-long.txt "What is the relay locker code in the final inventory addendum? Reply with the code only." --llama-server ./llama-b12977/llama-server --model ./Qwen3-0.6B-Q8_0.gguf --context 8192
```

The verified run identifies the fixture code as `amber-cove`, the full input token count, and the number of tokens evaluated by the model. The two counts must match. Try the same command with `--context 4096`: it exits with an error instead of dropping document text.

## Dependencies

- [llama.cpp b12977 CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz), SHA-256 `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Verify before extracting; keep its shared libraries with the executable.
- [Official Qwen3-0.6B Q8_0](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/resolve/23749fefcc72300e3a2ad315e1317431b06b590a/Qwen3-0.6B-Q8_0.gguf), SHA-256 `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`, 639 MB. See [Qwen's Apache-2.0 model card](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF) and [llama.cpp's MIT license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE). The ZIP does not redistribute these dependencies.

## Run on a document

Provide a UTF-8 text file up to 192 KiB and a question up to 2,400 UTF-8 bytes. Choose a 4,096 or 8,192-token local context setting with `--context`. Reserve 16 to 512 generation tokens with `--output`. The CLI counts the rendered chat prompt with the actual local tokenizer, applies the budget before generation and passes those exact token IDs to the model with context shifting disabled. It accepts the result only when the runtime reports that the entire token sequence was evaluated without truncation. The JSON records the file hash, input count, unused capacity, output limit, finish reason and answer. Exit 2 means the input or runtime did not pass these checks.

This release is a text-only local Qwen3 workflow. It does not use provider credentials or implement hosted million-token or image-bearing routes. A full input count proves transport, not guaranteed retrieval or answer accuracy. Run the complete tests with `CONTEXTSPINDLE_LLAMA` and `CONTEXTSPINDLE_MODEL` set to the dependency paths, then `python -m unittest discover -v`.

References: [DeepSeek model context specifications](https://api-docs.deepseek.com/quick_start/pricing/) and [llama.cpp server tokenization and completion](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).
