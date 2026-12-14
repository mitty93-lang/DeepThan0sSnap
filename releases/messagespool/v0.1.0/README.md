# MessageSpool v0.1.0

MessageSpool verifies a saved Anthropic Messages-compatible server-sent event stream. It checks which message completed, how its text blocks fit together, and what cumulative input and output token counts the stream declared. Use it to reproduce text-stream client behavior without replaying the original request or connecting to a provider.

`python3 messagespool.py example.sse`

The example is illustrative and reconstructs two text blocks, with 12 input and 9 output tokens reported in the captured events. The default receipt includes only each block's UTF-8 byte count and SHA-256, not the generated text. Add `--include-text` to see the text in your local output. Content is never executed.

Supply the saved SSE response body, without HTTP headers. A single message can contain multiple consecutively numbered text blocks. The implementation checks event/frame identity, block lifecycle, cumulative token counts and terminal stop. It accepts standard multiline data, comments and ping events; error or incomplete captures are rejected rather than treated as completed. Captures are limited to 2 MiB and 20,000 events. Input style is text only; tool use, extended-thinking blocks, citations deltas and other unsupported event types cause an error. Exit 0 verifies the supported captured structure; exit 2 means invalid or unsupported input. Token counts are reported from the capture, not independently re-tokenized.

This extends DS-CAP-03-02, Anthropic Messages API compatibility, alongside the synchronous [ReplyLoom](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/replyloom/v0.1.0) implementation. See [Anthropic's streaming Messages reference](https://platform.claude.com/docs/en/build-with-claude/streaming). No provider code, weights or credentials are bundled.

Verify using `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild with `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
