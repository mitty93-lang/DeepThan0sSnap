# RouteProof v0.1.0

Draft an OpenRouter provider-preference object without contacting OpenRouter or sending a prompt. Supply a model, a reviewed provider priority list, an exclusion list, and a snapshot of supported parameters. The report shows which entries pass, how they are ordered, and why others are excluded.

```sh
python routeproof.py example.json
python -m unittest -q
```

Python 3.10+, no dependencies. The five-provider fixture accepts two declared candidates and shows three different exclusion reasons: missing parameter, explicitly blocked, and no inventory entry. The emitted provider fragment uses the documented [OpenRouter provider selection fields](https://openrouter.ai/docs/guides/routing/provider-selection): `only`, `order`, `require_parameters`, and `allow_fallbacks`. Provider IDs are exact matches against the supplied input; do not use the example aliases in a live request. With fallback disabled the provider service can still use its documented model/endpoint behavior; do not treat this tool's shortlist as runtime enforcement.

Input is at most 1 MiB with 128 candidate rows and 64 priority entries. A successful plan exits 0. No eligible candidates yields no request fragment and exits 1. Malformed input exits 2 without a report. This software does not authenticate, call providers, submit a request, estimate cost, or validate server-side provider identity, capabilities, availability, privacy or model association. Review the exact identifiers and current official behavior before integrating the fragment. No credentials or prompt body are needed.

**DS-CAP-06-06, OpenRouter multi-provider aggregation**: initial offline provider preference planning. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
