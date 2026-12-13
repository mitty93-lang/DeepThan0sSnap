# VersionRoute v0.1.0

## About

VersionRoute tells application developers which model snapshot a name resolves to on a given date, within a particular provider and deployment. It helps teams review a model migration, catch use of retired names, and check whether a replacement meets the application's protocol and feature needs. A team can share the approved routing data separately from this open-source checker. The tool does not contact or route requests to an endpoint.

**DS-CAP-01-05: Model identifier and lifecycle mapping**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ and run from the extracted ZIP:

```sh
python version_route.py routes.json requests.json
```

The example records two resolutions, one retirement, and one unrecorded deployment. Exit 1 is expected. The route records use an illustrative operator-owned catalogue rather than asserting live routes.

## Inputs and decisions

- Each dated route record identifies `provider`, `scope` (a deployment or endpoint family), `model`, `from`, `until`, `state` and `source`. Time windows are start-inclusive and end-exclusive. Overlaps are rejected.
- An active record pins a `snapshot`, protocol list and feature list. An alias names a `target`. A retired entry may name one `approved_replacement`. All resolution stays inside the same provider and scope. The exact path and its provenance appear in the report.
- Each request identifies an ID, provider, scope, model, instant, protocol, required features, and whether an explicit retirement replacement is allowed. An automatically selected similar name is never used. A missing route is distinct from an explicit retirement. Incompatible features are named in the output.
- Exit 0 means all requests resolve compatibly, 1 means at least one does not resolve, and 2 means invalid input. A `ready` result describes the submitted catalogue at that instant, not a live endpoint check. The report includes SHA-256 digests of both inputs.

The [provider model and pricing page](https://api-docs.deepseek.com/quick_start/pricing/) documents aliases and version distinctions. Maintain source-backed dates and separate records for different providers or endpoints. Run `python -m unittest -v` and `sha256sum -c SHA256SUMS` to verify. Original code: MIT.
