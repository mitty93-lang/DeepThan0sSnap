# StreamReceipt v0.1.0

StreamReceipt checks whether a saved AI response stream ended normally and whether all recorded text fragments agree with the stream's final checkpoints. It helps developers diagnose truncated client logs and review saved transport fixtures offline. The default report gives text lengths and a source checksum, without repeating the recorded output. No network, model, credentials or API account is used.

**DS-CAP-03-01: OpenAI-format chat and Responses APIs.**
Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

With Python 3.11 or later, run `python streamreceipt.py responses example.sse`. The example reconstructs five characters across five frames. Add `--show-text` to inspect the actual text. Use `chat` for a saved Chat Completions SSE capture.

Provide exactly one UTF-8 SSE capture, at most 8 MiB, with blank-line event boundaries. The Responses parser checks contiguous recorded sequence numbers, text-slot identity, exact text checkpoints and explicit terminal events. Chat checks one chunk identity, distinct choice indexes, finish reasons and the `[DONE]` marker. A completed transport does not imply all choices stopped normally: review each reported reason. Exit 0 means structurally complete, 1 means incomplete or failed, and 2 means malformed or outside the supported text subset. This release does not run or parse tool calls, multimodal content or live streams.

References: [OpenAI streaming guide](https://platform.openai.com/docs/guides/streaming-responses), [WHATWG SSE event format](https://html.spec.whatwg.org/multipage/server-sent-events.html#event-stream-interpretation). The included capture is an original inert protocol fixture; no third-party code or model is copied. Original code under MIT.
