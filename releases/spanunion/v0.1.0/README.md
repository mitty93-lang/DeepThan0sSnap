# SpanUnion v0.1.0

Reduce repeated context without discarding any requested text. Supply byte ranges from explicitly selected local UTF-8 sources and their exact SHA-256 fingerprints. SpanUnion merges overlapping or adjacent intervals per source, records each request’s mapping, and recovers the exact original bytes from the saved bundle.

```sh
python spanunion.py pack . requests.json > context.json
python spanunion.py recover context.json west > west.txt
```

Python 3.11+ standard library. Ranges are zero-based byte offsets, start-inclusive/end-exclusive. The original fixture includes an accented character, overlapping ranges and repeated requests. Reported savings apply to source text only, not JSON metadata, serialized prompt length, or tokens. Bundles contain the actual text, so handle them like the original files. Checksums detect changes relative to stored receipts; they are not signatures. The CLI refuses missing or changed files, path aliases, bytes split within UTF-8, and inconsistent recovered blocks. It does not contact a model, run inference, or modify originals.

Verify with `python -m unittest -v` and rebuild using `python package.py ../SpanUnion.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
