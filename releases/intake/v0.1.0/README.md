# DeepThan0sSnap Catalogue Intake v0.1.0

## About

DeepThan0sSnap tracks the DeepSeek ecosystem: product names, model identities, hosted routes, local-serving options and the source references behind them. The intake tool converts a DeepSeek-format catalogue and matching source register into a checked, versioned snapshot. Researchers and platform teams can export JSONL for indexing or comparison without copying private notes, relying on a hosted service, or treating a vendor listing as proof of live availability. Publishing the source makes the conversion and evidence links independently reproducible.

## Quick start

Extract the archive and use Python 3.11+:

```sh
python intake.py export snapshot-v1.0.0.json --kind offering --with-sources
```

The starter returns 19 JSON lines, one per offering. Each line retains the supplied stable ID and can include direct source references. Filter by provider with `--provider DeepSeek`; omit `--kind` to export all record types. Redirection to a new `.jsonl` file makes the result suitable for a downstream importer.

## Reference

To normalize a matching catalogue and source-register pair from a separate authorized input, run `python intake.py normalize catalogue.json sources.json > snapshot.json`. The tool checks version compatibility, distinct identifiers, valid source locators and internal cross-references before it writes anything. It sorts output by stable ID, records SHA-256 for the two inputs, and exports only explicitly allowlisted fields. It does not fetch links or verify a documented provider route.

The public starter is an original structured index derived from supplied labels, IDs and source locators; it contains no original handoff archive, source prose, code, or private attachments. Its reference status is `handoff_reference`. Check [DeepSeek's source documentation](https://api-docs.deepseek.com/quick_start/pricing/) for current pricing and published model IDs. Pricing-page entries do not establish which checkpoint responds to an authenticated request.

Run `python -m unittest discover -q` to qualify the release. Original tool source: MIT. Provider materials remain subject to their respective rights.

Framework and project direction: **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.** Original release engineering: Clue (ChatGPT).
