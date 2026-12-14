# ServiceReceipt v0.1.0

## About

ServiceReceipt checks a draft or issued bill for standalone AI tools. Developers and procurement teams supply dated tariffs, a usage export, and statement totals. The tool shows how much each service should cost, pinpoints differences, and preserves the rate and input hashes needed to reproduce the check. It runs offline and requires no API account.

**DS-CAP-08-02: Ancillary tool and speech pricing**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

From the extracted ZIP, use Python 3.11+:

```sh
python service_receipt.py sample-tariffs.json sample-usage.json sample-statement.json
```

The example reconciles all five services. The failed search bills zero. The 15-minute transcription example calculates 0.029000 USD. The sample uses published list-rate values for illustration, with a constructed schedule and usage; replace the dates, prices and usage with your own records.

## Usage and billing rules

- `sample-tariffs.json` shows the format for dated rate revisions. Package sizes are 1,000 successful Search/Fetch requests, 1,000 OCR pages, 10,000 TTS characters, or 3,600,000 ASR audio milliseconds (one hour). Each tariff identifies provider, service, currency, source URL and price basis. Use end-exclusive tariff windows. Overlap, unknown dates, and currency mismatch stop the run.
- `sample-usage.json` shows unique events with explicit timestamps and a `standalone` endpoint marker. Search/Fetch events have quantity 1 and bill only on success. For volume-meter services, supply the billed quantity from your usage export; failed events carry quantity 0. In-model tools belong in token accounting and are rejected by this ledger.
- `sample-statement.json` declares the provider, currency, period, statement precision (0–6 decimal places) and per-service totals as decimal strings. Calculations use exact rational arithmetic and round once per service total, half up. Use a statement with that rounding rule. There is no tax, currency conversion, minimum-charge, or refund calculation.
- Exit 0 means totals reconcile, 1 means a missing or different charge, and 2 means invalid input. The JSON reports each charge, the selected source rate and SHA-256 for all three inputs. Positive difference means the statement is higher.

The [official pricing page](https://api-docs.deepseek.com/quick_start/pricing/) documents the standalone meter units. Promotions have their own effective dates. This tool never infers a tariff from the API name or checks a live invoice. Use [TokenMeter](https://github.com/mitty93-lang/DeepThan0sSnap) for token charges.

Run `python -m unittest -v`; verify with `sha256sum -c SHA256SUMS`. Original code is MIT.
