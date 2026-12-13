# DeltaReceipt v0.1.0

Check whether a locally saved Alibaba Cloud Model Studio text stream is complete and internally consistent. The receipt records the declared region and model, output byte count and digest, final status and optional reported usage without repeating the generated answer or reasoning text.

```sh
python deltareceipt.py example.sse metadata.json
python -m unittest -q
```

Python 3.10+, no dependencies. Supply the saved UTF-8 SSE response body and a separate JSON declaration of region, host and exact model ID. The illustrative capture reconstructs 12 answer bytes and seven reported tokens. It does not contain a real endpoint credential. Exit 0 means the capture conforms to this offline text profile; exit 2 means the capture cannot be verified by this profile.

The host check follows the documented [Alibaba Model Studio DeepSeek regional Chat Completions endpoints](https://www.alibabacloud.com/help/en/model-studio/deepseek-api); the event and usage shape follows [Model Studio's OpenAI-compatible streaming example](https://www.alibabacloud.com/help/en/model-studio/stream). The parser accepts six documented workspace host region labels without visiting them, validates stable model and completion ID, requires a finish and a terminal marker, and checks the summed token counts if a usage event is present. It handles comments and multiline data, accepts up to 4 MiB or 10,000 chunks, and rejects tool calls and multiple choices.

The declared host and region matching do not authenticate the capture, prove data residency, determine prices, or establish actual token counts. This is not a deployment or network client. Preserve the original capture privately when used with real inputs.

**DS-CAP-06-04, Alibaba Cloud Model Studio regional inference**: initial offline verification of captured regional text responses. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
