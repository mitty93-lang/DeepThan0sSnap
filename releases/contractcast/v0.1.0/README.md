# ContractCast v0.1.0
Convert a saved CSV export to typed JSON Lines. Supply a small column contract to preserve numbers, booleans and nulls without ad hoc spreadsheet conversions. The companion schema describes exactly what the converter emits. If any record fails, the tool emits no JSONL. It never invokes tools, evaluates formulas, runs a model or contacts a provider.

**Catalogue:** DS-CAP-03-04, Structured output and function/tool calling. This increment implements local structured output from an explicit data contract. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run with Python 3.10+:

    python contractcast.py contract.json example.csv > output.jsonl
    python contractcast.py contract.json --json-schema > schema.json

The input header must equal contract names in order. Integers must use canonical digits and optional minus; booleans are lowercase true/false; strings preserve text exactly. An explicitly nullable field maps an empty CSV cell to null. All columns remain required in the emitted object. The converter supports only this flat subset, not arbitrary schemas. It buffers up to 10,000 records before output; exit 2 emits an error but no JSON stream. Redirect to a new output rather than overwriting an existing result.

The supplied original archive inventory fixture includes quoted commas, embedded quotes and a blank nullable note. The optional independent oracle uses an existing local jsonschema installation to validate the actual output. Neither that validator nor any other dependency is needed for conversion. Verify `python -B -m unittest -v`; rebuild `python package.py ../rebuilt.zip`.
