# RouteReceipt v0.1.0
Audit saved model/provider metadata against the exact reviewed RouteProof plan. A read-only report separates preferred responses, another permitted provider, mismatches, missing evidence and failed calls. It emits only receipt IDs, categories and counts, not model prompts or output. A permitted alternative does not prove fallback happened or was allowed at runtime.

**Catalogue:** DS-CAP-06-06, OpenRouter multi-provider aggregation. Additional offline metadata evidence only. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Use Python 3.10+:

    python routereceipt.py routeproof-plan.json example.json --plan-sha256 c97d031f0cf7208927c85f0fcf166fffea701f8757427fb9e2a204b3ac83f5cb

The exact bundled [RouteProof output fixture](https://github.com/mitty93-lang/DeepThan0sSnap/blob/162606c7099699df9754fe68609245f22ae49560/releases/routeproof/v0.1.0/EXPECTED.json) is illustrative; the receipt inputs are illustrative separately authored controls and are not claimed as provider captures. Use reviewed, extracted metadata and a separately approved digest for the plan. Exit 0 every receipt shows the reviewed model and a permitted provider, 1 shortfalls or failed rows, 2 invalid input. The tool cannot authenticate receipt provenance, infer why a provider was selected, or verify a vendor's live policy. No authentication, remote requests, billing or model inference occur.

Verify with python -B -m unittest -v and sha256sum -c SHA256SUMS. Rebuild with python package.py ../rebuilt.zip.
