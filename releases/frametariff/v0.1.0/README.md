# FrameTariff v0.1.0

Check how per-clip rounding differs from rounding a pooled duration. FrameTariff reads local PCM WAV frame counts, verifies the source SHA-256s, and calculates both scenarios with exact fractional durations and decimal arithmetic. It does not join the audio, contact a provider, or assume either scenario is an actual provider’s policy.

```sh
python frametariff.py . plan.json
```

Python 3.11+ standard library. Set your scenario’s currency label, positive whole-second quantum, minimum units per billed item, and exact decimal cost per quantum. List only reviewed WAV basenames and hashes. The original analytic fixturing uses silence at two rates and a fictional USD tariff. Its duration is exactly 16003/16000 sec, so it does not fit into one second. Change `minimum_quanta` to 2 to obtain four per-clip units versus two pooled units. This is planning arithmetic, with no taxes, exchange rates, fees, or vendor validation. Truncated audio or invalid manifests exit 2 without producing a quote.

Verify with `python -m unittest -v` and rebuild with `python package.py ../FrameTariff.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
