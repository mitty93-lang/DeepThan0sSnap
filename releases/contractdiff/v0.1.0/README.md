# ContractDiff v0.1.0

ContractDiff checks whether changing a JSON argument contract will reject requests that used to work. Compare the contracts before switching a model, tool definition, or downstream application. The report also answers the reverse question, which matters for rollback: would the older contract accept every request accepted by the replacement?

Run `python3 contractdiff.py old.json new.json` from the extracted release. The recycling example shows a newly required count, removal of an optional notes field, and a changed list of permitted materials. See both directions in the JSON output. The exit status is 0 if the new contract accepts all old requests, 1 if it rejects any, and 2 if there is invalid or unsupported input.

The input is a local UTF-8 JSON Schema document, not a full tool descriptor. Extract the argument schema into each file. Supported: closed objects, stated required properties, homogeneous arrays with optional length limits, single primitive types, and string enumerations. Fields must be declared before they can be required. Title and description do not affect acceptance. Schema references, alternate conditions, formats, and arbitrary keywords are rejected rather than ignored. The report names schema locations and gives reasons; a null in the location array means any array element. It does not process real requests, execute tools, or contact model services. It compares data acceptance, not business meaning.

This release covers contract evolution under DS-CAP-03-04, Structured output and function/tool calling. ShapeGate separately validates actual instances. The standard library-only implementation is available under MIT and applies the supported semantics of [JSON Schema Validation Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation) and [JSON Schema Core](https://json-schema.org/draft/2020-12/json-schema-core).

Verify with `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`. Rebuild using `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
