# ExportProjection v0.1.0

Prepare a smaller local JSONL export by copying only reviewed scalar fields. Declare the exact input hash, JSON Pointer path, output name, expected type and whether each field is required. The output never copies a whole object or array. A separate receipt reports withheld line numbers and reasons without echoing source values.

```sh
python exportprojection.py records.jsonl plan.json > approved.jsonl
python exportprojection.py records.jsonl plan.json --receipt
python exportprojection.py records.jsonl plan.json --require-all --receipt
```

Python 3.11+ standard library. Review the allowlist before sharing anything; approved values can still contain personal information. JSON Pointer supports `~1` for slash and canonical numeric array indexes. Optional missing values are omitted, while wrong types and missing required fields withhold that record. With `--require-all` a withheld record returns exit 1 without data. Malformed or altered inputs exit 2. The original sample tests omitted narrative/account data, accented approved labels, an array value and a boolean keyed with a slash. The tool makes no consent determination and does not send or modify an export.

Verify with `python -m unittest -v` and rebuild with `python package.py ../ExportProjection.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
