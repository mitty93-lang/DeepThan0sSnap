# RegionHandoff v0.1.0
RegionHandoff checks whether documented primary and fallback routes stay approved across each phase of a planned model handoff. It uses the existing RegionClasp policy checker on separately pinned, saved route bundles. It finds approvals that are valid today but expire before the planned work is over, and won't count two aliases for the same route as independent fallbacks. No live endpoints are accessed.

```sh
python -B regionhandoff.py plan.json --route primary=primary.json --route fallback=fallback.json
python -B -m unittest -q
```

The fictitious route example passes through December 16 inclusive and holds December 17–18 when the only fallback's reviewed terms expire. Each phase names a primary and optional fallbacks, and declares how many reviewed fallbacks must remain valid. Phase dates are inclusive and must cover the handoff continuously. The validity window and review-age test are monotone bounds under a fixed document and policy, so checking the first and last dates verifies every date within a phase. Change the phase boundary when policy or terms change. Use exact saved terms retained as the raw JSON string inside each route bundle and keep the independent plan pins separate. The JSON output carries only route aliases, dates, hashes, status and reason codes, not the contents of agreements or endpoints. Exit 0 meets declarations, 1 policy hold, 2 invalid evidence. The program cannot discover regions, confirm provider promises, or apply a routing change.

Catalogue **DS-CAP-08-04 — Provider-specific processing region and data terms**. Includes unchanged public [RegionClasp](https://github.com/mitty93-lang/DeepThan0sSnap/tree/8af63e6cd87dd9d33ec717151c8e2a2c50a2b9a7/releases/region-clasp/v0.1.0). MIT, Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Python 3.10+; rebuild with `python -B package.py rebuilt.zip`.
