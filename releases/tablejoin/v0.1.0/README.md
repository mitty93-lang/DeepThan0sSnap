# TableJoin v0.1.0

Combine a set of explicitly ordered saved CSV pages into one table. TableJoin requires the exact same header, checks each page’s SHA-256, rejects repeated row keys, and records source pages plus physical line ranges for each output row. Multiline quoted cells survive unchanged.

```sh
python tablejoin.py . manifest.json > joined.csv
python tablejoin.py . manifest.json --receipt > receipt.json
```

Python 3.11+ standard library. Supply reviewed UTF-8 CSV exports and list their basenames and SHA-256 in order. The original two-page sample yields three records; its first row spans lines 2–3. Key comparison is exact; it never merges similar names or decides which duplicate to keep. Invalid inputs exit 2 with no output. This is a post-extraction utility: it does not run OCR or open workbooks. CSV values remain literal for data pipelines. To avoid formula interpretation with untrusted text, inspect the output in a plain-text viewer or import all columns as text in spreadsheet software.

Verify with `python -m unittest -v` and rebuild with `python package.py ../TableJoin.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
