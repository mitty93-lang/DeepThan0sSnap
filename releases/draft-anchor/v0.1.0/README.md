# DraftAnchor v0.1.0

## About

DraftAnchor is a local editing desk for plain text and Markdown files. Open a document, select an excerpt, and give the local model an editing instruction. Compare the proposed wording with the original, then discard the draft or download an edited copy. Writers, support teams and developers can use it to polish notes and documentation without giving a cloud service the document or letting a model overwrite files. The MIT-licensed source, model setup and browser tests are public so teams can inspect and adapt the workflow.

**DS-CAP-04-02: Desktop and local-file agent workflows.**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Download the ZIP from the [public release index](https://github.com/mitty93-lang/DeepThan0sSnap/blob/main/publication/index.json) and extract it. The verified setup uses Linux x86-64, Python 3.11 or later, and a desktop browser. Install the pinned model and runtime from the sources below; no hosted service or key is needed.

```sh
python draft_anchor.py --llama-server ./llama-b12977/llama-server --model ./SmolLM2-135M-Instruct-Q4_K_M.gguf
```

Open the printed loopback URL in a browser on the same machine. Choose the bundled `example-notes.txt`, select the sentence containing “smal notebook,” enter `Correct the spelling of smal to small. Keep the sentence.` and select **Draft edit**. The verified draft contains “small notebook.” Choose **Save edited copy** to download `example-notes.edited.txt` or **Discard edit**. The original remains unchanged either way.

## Local model setup

- [llama.cpp b12977 Linux x64 CPU archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz), archive SHA-256 `59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b`. Verify the archive before unpacking, then keep the shared libraries next to its executable.
- [SmolLM2-135M-Instruct Q4_K_M GGUF](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/09816acd5d99df7be770d85ea30822623dab342c/SmolLM2-135M-Instruct-Q4_K_M.gguf), weights SHA-256 `2e8040ceae7815abe0dcb3540b9995eaa1fa0d2ca9e797d0a635ae4433c68c2d`, approximately 105 MB. Upstream [SmolLM2 model card and Apache-2.0 terms](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) and [llama.cpp MIT license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) remain applicable. The ZIP does not redistribute these dependencies.
- The launcher checks the model and executable hashes and starts the inference service on loopback with a random key. The editor sends only the selected text and editing instruction to that process. Text outside the selection remains in the browser. Draft output is displayed as literal text and does not run scripts, open paths or modify files on the server.

## Supported editing workflow

Choose a UTF-8 `.txt` or `.md` file up to 250 KB, with LF or CRLF line endings. Select at most 2,400 characters and use an instruction up to 400 characters. When nothing is selected, the whole file is eligible if it fits that limit. The browser writes only the reviewed download and preserves existing line endings and a UTF-8 byte-order mark. Use `--port` if 8764 is already occupied. Close the terminal process to stop the local editor. Proposed edits are drafts: inspect case, punctuation and wording before saving, especially on larger requests.

## Reproduce the tests

`python -m unittest discover -v` runs the input test by default. To run all five tests, install Python Playwright 1.62.0 and use a [Chrome for Testing headless shell](https://googlechromelabs.github.io/chrome-for-testing/) executable. Set `DRAFTANCHOR_LLAMA`, `DRAFTANCHOR_MODEL`, and `DRAFTANCHOR_CHROME` to the three executable/model paths, then rerun the command. The tested browser workflow covers a real model-generated edit, byte-preserving output outside the selection, a separate download, discard, refusal of a binary fixture, and rejection of cross-origin draft requests.

Reference capability: [DeepSeek’s desktop download](https://www.deepseek.com/en/download/) and [desktop harness repository](https://github.com/deepseek-ai/deepseek-harness). DraftAnchor is an original, review-first local editor; it does not copy the provider's software or act as its client.
