# VisionHarbor v0.1.0

**DS-CAP-01-02: Native text and image input.** Ask a question about a PNG or JPEG on your computer, then follow up about the same image. The browser keeps one active image per tab while the local service runs. The CLI returns single answers with image and model hashes.

Use Python 3.11+ on Linux x86-64. In an isolated virtual environment, install Pillow with `python -m pip install Pillow==13.0.0`; Playwright in requirements.txt is for qualification, not for using the app. Download the [CPU runtime archive](https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-ubuntu-x64.tar.gz), [model](https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/b9e4379657e1450d04d02eec8e345667265b0a00/SmolVLM-256M-Instruct-Q8_0.gguf), and [vision projector](https://huggingface.co/ggml-org/SmolVLM-256M-Instruct-GGUF/resolve/b9e4379657e1450d04d02eec8e345667265b0a00/mmproj-SmolVLM-256M-Instruct-Q8_0.gguf). Check the archive hash in release-metadata.json before unpacking and keep its libraries beside llama-server. Then run:

    python visionharbor.py --runtime /approved/llama-server --model /approved/model.gguf --projector /approved/projector.gguf serve

Open http://127.0.0.1:8095 locally. Upload one PNG or JPEG and ask a question. The tool verifies the image digest, applies EXIF upright orientation, drops source metadata and submits normalized bytes to the authenticated loopback model only. No weights are redistributed. The rights-cleared 24 original analytic image panels test a narrow color task through twelve paired image swaps, not general vision performance.

ChromaLens helper source is reused unchanged under MIT. The [ThreadHarbor stylesheet](https://github.com/mitty93-lang/DeepThan0sSnap/tree/e82c9892b480dadb67f3e30e7936662fa9fa0b93/releases/threadharbor/v0.1.0) is reused with additional form rules. Official llama.cpp b12977 tar SHA-256 59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b. Model and projector are SmolVLM-256M-Instruct at exact source revision b9e4379657e1450d04d02eec8e345667265b0a00, Apache-2.0; exact hashes in release-metadata.json. Their sizes and licenses are distinct from the MIT wrapper.

## Independent breadth test

The separate frozen suite contains 12 original geometric/counting/printed-word images, generated before querying the model. The strict score was 7/12: shapes 2/4, counting 1/4, controlled printed-word recognition 4/4. The square and triangle were both called circles. Incorrect or verbose count responses were retained in the qualification and counted as failures. Use the app to explore image questions; do not use this model as a reliable counter or shape classifier. The original 24-case color test is reported separately in qualification.json.

For an independent Linux x86-64 CPU runner, provision Python with the pinned requirements and stage the four pinned upstream files as documented in ChromaLens: runtime.tgz, model.gguf, projector.gguf, and [Chrome for Testing headless-shell 159.0.8154.59 archive](https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.59/linux64/chrome-headless-shell-linux64.zip) as chrome.zip. Run `bash qualified-host.sh /absolute/pinned-files /absolute/existing-evidence-directory`. The script verifies the archives before extraction; no browser-to-internet traffic is needed. Use the CLI directly on one local PNG or JPEG:

    python visionharbor.py --runtime /approved/llama-server --model /approved/model.gguf --projector /approved/projector.gguf ask my-photo.png SHA256 "What is visible in this image?"

Replace SHA256 with the result of `sha256sum my-photo.png` (the first field). Then use `serve` and open http://127.0.0.1:8095 for the browser interface. The app keeps the active image and prior turns in local process memory. It never writes them to disk and does not accept remote browsers. Contents are not uploaded to an inference provider.

## Chat about one image

1. Start the local server using the command above and open http://127.0.0.1:8095.
2. Choose a PNG/JPEG and ask your first question. With no new file selected, the next request includes the existing active image and earlier chat turns.
3. Selecting a replacement image starts a new conversation when inference succeeds. The previous image and turns are removed from the active session. Reset clears both without inference. After a stale or expired session, follow the message to reset or start again.

The service is bound to IPv4 loopback, uses an unguessable in-memory capability scoped to each tab, retains up to four active sessions, and expires sessions after 10 idle minutes (the next request performs eviction). Six requests per image, 2,400 UTF-8 bytes across current text context, and a 4 MiB upload cap bound memory; the HTTP handler executes requests one at a time. Restarting clears all sessions. There is no transcript file, account, or remote inference. Other local software running under the same user is outside this isolation. Replacement/reset remove references from the app; they are not a secure erase of process memory. Old images and turns are not sent to the inference runtime after replacement, and prompt caching is disabled in the inference request. Model outputs still vary by question and may give incorrect information.

## About

VisionHarbor gives a researcher, educator, or developer a quick way to ask about a private photograph or visual fixture on a Linux desktop without sending the image to an inference provider. Read back answers through the CLI as JSON with model and image hashes, or use the same model through the local browser for follow-up questions. A 390-pixel touch-enabled browser viewport was exercised; the service is loopback-only and is not a native phone application. The source is inspectable and the shipped images let readers reproduce the result.

**Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.**
