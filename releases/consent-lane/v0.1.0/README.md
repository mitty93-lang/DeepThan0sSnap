# ConsentLane v0.1.0

## About

ConsentLane helps a consumer AI application separate data that can be considered for model improvement from data it should keep out of the improvement pipeline. Application owners and privacy teams can replay decisions from consent history, check how a withdrawal changes eligibility, and produce a local file containing only eligible records. Reports use opaque IDs and omit the original text and account identifiers.

**DS-CAP-08-03: Consumer-service data collection and model-improvement use**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ from the extracted ZIP:

```sh
python consent_lane.py policy.json history.json records.json --as-of 2026-12-13T09:00:00Z
```

The example returns one eligible record. The others were collected before the current grant, have no current grant, or have a type excluded for their route. Historical replay produces a report only.

For a current export, use actual opaque IDs and your application's authoritative consent and policy data, then run:

```sh
python consent_lane.py app-policy.json consent-events.json application-records.json --write-allowed eligible.jsonl
```

The export goes to a new local file; on POSIX it is owner-only. It contains opaque record IDs, content kind and eligible text, but no subject or route values. The report never prints original text. No data are sent or used to train a model.

## Rules and inputs

- The policy identifies application routes, their eligible content types and the export eligibility period. Supported inputs are prompts, assistant replies, text uploads and feedback represented as text. It does not open actual attachment files.
- Consent events carry an opaque subject, exact route, timestamp and grant or withdrawal. No opt-in means exclusion. Withdrawal blocks later exports. A regrant applies prospectively and does not reauthorize content from before the resumed grant. A repeated grant without a state change does not reset eligibility.
- Each record has a unique ID, subject, route, kind, creation time and text. At the exact retention cutoff it is excluded even with a current grant. Unknown routes and future records are excluded. Reports explain decisions with stable codes.
- The workflow controls export eligibility only. It does not delete source records or recall earlier exports. It does not remove personal information from eligible text; apply your own data minimization and review before any training.

Inputs are limited to 4 MiB each, 20,000 consent events and 10,000 content rows. Run `python -m unittest -v` and `sha256sum -c SHA256SUMS` to verify. The [DeepSeek consumer privacy policy](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html?os=v0) describes consumer inputs and purposes. This local workflow implements the policy and settings you supply; it does not query a user's provider account or change provider behavior. Original code: MIT.
