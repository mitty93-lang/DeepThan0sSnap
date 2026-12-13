# QuoteTrace v0.1.0

QuoteTrace lets a reader check that a selected citation still points to the same exact excerpt and revision in a saved research packet. Use it to hand off source notes, rerun citation checks after edits, or spot a packet that was re-exported after review. It consumes local files only and writes no excerpt text into the check receipt.

```sh
python3 quotetrace.py pin example-packet.json example-selection.json > manifest.json
python3 quotetrace.py verify example-packet.json manifest.json
```

Start with a CiteSpindle v1 export. Each selection has a unique ID, revision ID and zero-based UTF-8 byte bounds `[start_byte,end_byte)` in the decoded excerpt. The manifest pins the precise original JSON file bytes, the selected range digest and the recorded parent revision. Keep the reviewed manifest where packet edits cannot also alter the expected hash. Do not reformat the packet before verification. This archive's demonstration uses invented revision IDs and original text; its example URLs are structural placeholders, not evidence about Wikipedia.

The receipt reports verified revision URLs, problems and the original packet's capture-failure count. A verified citation proves consistency with the pinned local packet, not that the source was independently authentic or that the selected words support a claim. A saved partial packet may contain valid citations without being a complete result. Exit 0 means locally verified, 1 means a mismatch, and 2 means malformed input. The CLI does not fetch a URL or follow article instructions.

This release extends **DS-CAP-05-02, Multi-step search, page fetch and URL reading**, downstream of [CiteSpindle](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/citespindle/v0.1.0). Verify with `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; reconstruct with `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
