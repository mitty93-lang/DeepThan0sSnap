# RegionClasp v0.1.0

## About

RegionClasp checks a proposed AI model deployment against the terms approved for that exact provider, product, deployment, endpoint and region. It gives architects, privacy teams and procurement teams a machine-readable decision before an endpoint is approved for use. A separate policy pins the reviewed terms by SHA-256 and defines the allowed hosting and processing regions, age of the review, maximum retention, model training use, and lifecycle stages. The source and fixtures are public under MIT so teams can inspect the rules and run them in an existing deployment pipeline without sharing contracts or prompts.

**DS-CAP-08-04: Provider-specific processing region and data terms.**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Download the release ZIP linked from the [project catalogue](https://github.com/mitty93-lang/DeepThan0sSnap/blob/main/publication/index.json), extract it, and run with Python 3.11 or later. No libraries or API credentials are needed.

```sh
python region_clasp.py deployment.json terms.json policy.json --as-of 2026-12-13
python -m unittest discover -v
```

The approved example returns `"allowed": true` and an empty reasons list. Its provider, endpoint and contract are fictitious; the ZIP never contacts that address. Changing the endpoint or modifying even one byte of approved terms produces a denial.

## Set up a real gate

1. Export a deployment record with the canonical provider, product, deployment ID, complete HTTPS endpoint path and selected region. The parser requires ASCII lower-case codes and an exact match. Use URLs without credentials, query strings or fragments.
2. Record the applicable agreement revision and public source, approved review and expiry dates, exact hosting and permitted processing regions, maximum contract retention in days, training-use status and lifecycle. Regions must be named: entries such as `global` or `unknown` are not an approved region list. Keep real agreements outside the repository. The tool accepts no prompt or account payloads.
3. Have the reviewing team pin the terms record's SHA-256 in the deployment policy and set its own allowable regions and data-use thresholds. Keep this approved policy in a trusted repository or CI configuration. The hash detects later change; authority comes from that managed policy.
4. Run without `--as-of` for the current UTC review date. Exit 0 is approval under the supplied policy, 1 is a decision rejecting deployment, and 2 is invalid input. Forward the JSON receipt and reason codes to the approval workflow. It includes file hashes and no endpoint URLs or agreement references. Use fixed dates only to replay historical decisions.

The tool evaluates the exact operator-supplied records. It does not discover processing locations, inspect live service settings, provide legal review, or move data. Reapprove terms when the provider, product, endpoint, contract or region changes. This v0.1.0 workflow works with any route you represent accurately in its local input schema; it does not bundle provider promises.

## References
See [Microsoft Foundry deployment types](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types) for deployment and processing scope distinctions and [Google Cloud's model-specific route documentation](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/maas/deepseek/deepseek-v41-flash) for region selection on that provider. Neither service receives a request from this tool.
