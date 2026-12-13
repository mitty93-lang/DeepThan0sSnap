# ChromaLens v0.1.0

**Catalogue: DS-CAP-01-02, Native text and image input.**

## About

ChromaLens answers a question about each photo or diagram in a local batch. Analysts and developers can use it to add short visual labels to collections or check a batch of questions before building a larger multimodal workflow. Each response includes the image hash and model revision, so the same input can be audited and replayed. The source and scripts are free to inspect and adapt under the included license. The checkpoint and runtime are distributed separately under their original open licenses.

## Verified quick start

Use Python 3.11+ on Linux x86-64. Download the pinned [llama.cpp b12977 CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz) (SHA-256 `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`); keep `llama-server` beside the archive's libraries. Download the exact [SmolVLM checkpoint](https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/b9e4379657e1450d04d02eec8e345667265b0a00/SmolVLM-256M-Instruct-Q8_0.gguf) and matching [vision projector](https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/b9e4379657e1450d04d02eec8e345667265b0a00/mmproj-SmolVLM-256M-Instruct-Q8_0.gguf). Verified model file hashes are in `release-metadata.json`. ChromaLens checks the CPU executable and both model files before starting.

```sh
python fixture_images.py demo-images
python chromalens.py jobs.jsonl --root demo-images \
  --runtime ./llama-b12977/llama-server \
  --model ./SmolVLM-256M-Instruct-Q8_0.gguf \
  --projector ./mmproj-SmolVLM-256M-Instruct-Q8_0.gguf \
  --max-tokens 16
```

The three original sample images produce the correct red, blue and green answers with the same question, across PNG and JPEG. See `example-results.jsonl` for the replay. Per-job results are written as JSON lines to stdout. Invalid images return an error for that job, and the remaining items still run.

## Inputs and operation

Use up to 100 JSONL job records per pass. Each record has a distinct `id`, relative `image` path within the named root, and `question`. Images must be framed PNG or baseline/progressive JPEG, at most 4 MiB and 2048 by 2048 pixels. The program starts one authenticated loopback runtime for that batch, sends image bytes directly to it without resolving remote URLs, and closes it after processing. Exit status 0 means all jobs completed, 1 means at least one error or token-limited answer, and 2 means startup or input-file failure. Inspect the model's text before using it as a verified label. The release qualifies English question answering on the included image fixtures and does not reproduce the DeepSeek checkpoint.

For the nine release tests, export `CHROMALENS_RUNTIME`, `CHROMALENS_MODEL` and `CHROMALENS_PROJECTOR` to the respective absolute paths and run `python -m unittest -q`. Tests include actual local visual inference and an explicit truncated answer.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
