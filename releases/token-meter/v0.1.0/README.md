# TokenMeter v0.1.0

## About

TokenMeter calculates model API usage charges from a tariff book and metered events supplied by the operator. It separates cached input, uncached input and output; picks the rate revision, timezone and peak/off-peak band; and leaves a trace linking each event to its source and promotion. Teams can reconcile estimated token charges before comparing them with an invoice. It never connects to a provider or submits billing requests.

Catalogue objective: **DS-CAP-08-01: Token, cache and time-of-day pricing**. Created under the direction of **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Quick start

Requires Node.js 20+ with ICU timezone data. Extract the complete ZIP and run:

```sh
node token_meter.cjs sample-tariffs.json sample-events.json
node --test test.cjs
```

The sample prints a USD estimated total of `0.065000`, with one peak event, one boundary off-peak event and one holiday off-peak event. The illustrative rates and holiday are not an actual provider tariff.

## Files and rules

Use `sample-tariffs.json` as the required field template. Rates are decimal strings in currency units per million tokens. Revision windows are half-open in UTC. Peak windows are half-open in the stated IANA timezone, and weekdays use 0=Sunday. Split windows that cross midnight into two days. Explicit local holiday dates override peak windows. Capture the effective dates, rate publication and policy/calendar source, promotion status and timezone that apply to the exact provider, model, model version and route. An omitted promotion can be represented as `none`. A null revision end means open-ended. Node's host timezone database supplies daylight-saving transitions.

Use `sample-events.json` as the event template. All timestamps must be ISO UTC with seconds; a three-digit millisecond part is optional. Each event needs a unique ID and safe integer nonnegative metering counts. A prompt total must equal cache hits plus misses. Undocumented events, overlapping schedules and mixed-currency aggregation fail with exit 2 rather than guessing.

The output keeps exact 12-place decimals for component and total amounts and rounds the aggregate half-up to six places. Taxes, credits, minimums, commitments and provider invoice rounding are outside this local calculation. Limits: 5,000 rate revisions, 100,000 events, 8 MiB tariff file, 32 MiB event file. Both raw input SHA-256 digests are included. Original code is MIT. Primary references: [official pricing](https://api-docs.deepseek.com/quick_start/pricing/) and [usage meter fields](https://api-docs.deepseek.com/api/create-completion/).
