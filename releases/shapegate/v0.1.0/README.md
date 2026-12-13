# ShapeGate v0.1.0

ShapeGate checks whether JSON from a model fits the data contract your application expects. It rejects malformed JSON and reports the exact rule and field that failed. Use it to check support-ticket summaries, structured document extraction, or batches of model responses before putting them into storage.

This release delivers application-side validation for **DS-CAP-03-04, Structured output and function/tool calling**. ShapeGate validates JSON without executing tools, generating model responses, or calling an external API. Teams can use the same inspectable validator across models and providers.

Created under the direction of **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Quick start

Use Python 3.11 or newer. Install the pinned libraries and try the included support-ticket example:

```sh
python -m pip install -r requirements.txt
python shapegate.py --schema contract.json example.json
python shapegate.py --schema contract.json --jsonl example.jsonl
```

The first command with an input file exits 0. The JSONL example exits 1 because its second record has an invalid date. For pipelines, pass `-` as the input to read standard input. A JSON report includes schema and record SHA-256 digests, acceptance counts, and rule and field pointers for rejected records. It omits submitted field values. Field names may appear in pointers.

## Contract behavior

- Use a trusted local JSON Schema Draft 2020-12 contract. The validator accepts references under `#/$defs/` and never retrieves external references. Custom IDs, dynamic anchors and custom drafts are rejected.
- Date, IPv4, IPv6 and UUID formats are asserted. Other `format` names are annotations. JSON numbers use Python integers or finite binary floats.
- Inputs are UTF-8 JSON or JSONL. Duplicate keys and non-finite numbers are rejected. Blank JSONL records are invalid; the final newline is accepted. Limits: 256 KiB for a schema or record, 10 MiB and 10,000 lines per JSONL batch, and 20 reported problems per record.
- Exit codes: 0 all accepted, 1 input rejected, 2 schema or file error. Validation is not a sandbox for untrusted schemas; administrators own the contract and its regular expressions.

## Verification, license and reference

Run `python -m unittest -v` for the CLI, contract, and malformed-input tests. Run `sha256sum -c SHA256SUMS` and `python package.py /tmp/shapegate-rebuilt.zip` to verify and reproduce the ZIP with the same Python version.

Original source: MIT. Libraries are installed separately under their own licenses. See the [JSON Schema Draft 2020-12 validation specification](https://json-schema.org/draft/2020-12/json-schema-validation) and [python-jsonschema documentation](https://python-jsonschema.readthedocs.io/en/stable/validate/).
