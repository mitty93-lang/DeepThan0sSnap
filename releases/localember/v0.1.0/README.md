# LocalEmber v0.1.0

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## About

LocalEmber gives desktop developers and model evaluators a way to run an open-weight text model entirely on their own CPU. Run the same pinned model through a command line or a local JSON API for small text-generation experiments or desktop integration. The runtime exposes the generated text, token counts and stop reason without storing prompts or sending them to a cloud service. This is the DeepThan0sSnap **DS-CAP-07-01 Customer-operated open-weight inference** increment.

The ZIP contains code, instructions, exact model checksums, and qualification evidence. It does not redistribute model files or include an execution facility for generated text. Operators can inspect the code, verify the model independently and reproduce the test on their own system.

## Quick start

Tested on Python 3.12, Linux x86-64 CPU. Model files total about 133 MiB. Allow at least 1 GiB of available RAM. Install the pinned separately licensed Python dependencies in a clean environment and fetch the pinned upstream files once:

```sh
python -m pip install -r requirements.txt
python fetch_model.py model
python localember.py --model-dir model generate example.json
```

The first result reports that a solar panel converts sunlight into electricity. The second intentionally demonstrates the length limit. Check `stop_reason`: `stop` means the model generated an end marker; `length` means the requested maximum was reached. Generation runs offline after setup.

## HTTP use

```sh
python localember.py --model-dir model serve --port 8071
curl http://127.0.0.1:8071/health
curl -H 'Content-Type: application/json' --data-binary @example.json http://127.0.0.1:8071/generate
```

The service binds to IPv4 loopback. It is an operator-local endpoint for scripts on the same machine, not a multi-user service. It has no open listener for other devices, no remote management, no prompt logs, and no browser cross-origin support. Both commands load the same model with its byte hashes checked. Stop the server with Ctrl+C.

### Request and response

Request is exactly `{"prompts":["your text"],"max_new_tokens":16}`. Send one to four nonempty prompts, each at most 1,024 UTF-8 bytes and 256 model tokens after formatting; request 1–48 new tokens per prompt. JSON remains bounded at 16 KiB. The decoder is greedy; prompt results in a request run sequentially on one loaded session, in order. It keeps cached attention states while decoding only one token at each step after the prompt. The output includes the model ID, per-request time, and per-prompt text, counts and stop reason. HTTP 400 means invalid input, 403 means rejected origin or host, 413 means body length outside limits, and 415 means the request needs JSON with a Content-Length. The server exchanges JSON only; generated text is never executed.

### Tests and measurements

```sh
LOCALEMBER_MODEL="$(pwd)/model" python -m unittest -v
python benchmark.py model
```

Without `LOCALEMBER_MODEL`, the input and API-contract tests run and model integration cases are skipped. [Measured benchmark](benchmark-result.json) reports three initialization runs and three warmed requests with two prompts. Batch outputs match the same prompts sent one at a time. Timing measures this hardware and software, not other machines or output accuracy.

### Sources and rights

Original code: MIT, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The separately downloaded [SmolLM2-135M-Instruct revision](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/12fd25f77366fa6b3b4b768ec3050bf629380bac) is published by Hugging Face under Apache-2.0. The [lock file](model-lock.json) states the exact revision, path, size and SHA-256. The model backend uses the documented [ONNX Runtime Python API](https://onnxruntime.ai/docs/api/python/api_summary.html) and CPU execution provider. This release does not claim parity with a named commercial hosted model, accelerator cluster or arbitrary ONNX formats.
