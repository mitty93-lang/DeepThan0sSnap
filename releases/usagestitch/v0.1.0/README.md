# UsageStitch v0.1.0

UsageStitch checks a standalone AI-services bill when usage exports overlap. Supply separately recorded SHA-256 pins, the per-collector exports, dated tariffs, and the statement. It reconciles each service using ServiceReceipt, shows both members of agreeing overlaps, reports missing or incorrect charges, and stops if a collector's bytes or an event conflict. The CLI reads saved local inputs only.

## Run

```sh
python -B usagestitch.py plan.json sample-tariffs.json sample-statement.json --segment collector-a=collector-a.json --segment collector-b=collector-b.json
python -B -m unittest -q
```

The example has eight observations with six unique events. Both reports contain the same OCR and TTS events; they are charged once. The reconstructed invoice reconciles OCR at $0.022500 and speech-to-text at $0.029000. These are demonstration data, not current quotes. To review another invoice, preserve your independently recorded source digests and use the exact labels in your plan. Equal event IDs between collectors must refer to the same event and agree in all fields. Repeated event IDs within a collector export stop processing. The result attributes calculated charges to dated rate IDs and source URLs; a trusted collector inventory is required to infer completeness. Exit 0 reconciled, 1 statement discrepancies, 2 invalid input. The report includes event IDs and service billing data; handle it as you would the usage exports.

Catalogue: **DS-CAP-08-02 — Ancillary tool and speech pricing**. The bundled ServiceReceipt engine is unchanged from the [published original](https://github.com/mitty93-lang/DeepThan0sSnap/tree/5817273a4a6e69eb4f9949be8f4bfb86ded16926/releases/service-receipt/v0.1.0). MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
