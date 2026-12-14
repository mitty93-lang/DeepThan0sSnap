"""Independently parse and validate the actual emitted JSONL and schema."""
from pathlib import Path
import json
import sys
import jsonschema
rows=[json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]
s=json.loads(Path(sys.argv[2]).read_text())
validator=jsonschema.Draft202012Validator
validator.check_schema(s)
for r in rows: validator(s).validate(r)
assert rows==[dict(item="Maps, oversize",count=12,labelled=True,note=None),
              dict(item="Reading cards",count=0,labelled=False,note='drawer "B"')]
assert type(rows[0]["count"]) is int and type(rows[0]["labelled"]) is bool
print("Independent JSON Schema validation passed for both exact typed records.")
