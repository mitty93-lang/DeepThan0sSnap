# JobTrace v0.1.0

Review saved Hugging Face Jobs snapshots locally. JobTrace shows known lifecycle stages, reports the elapsed queue and runtime when timestamps are available, and compares two snapshots to show what changed.

```sh
python jobtrace.py current.json --earlier earlier.json
python -m unittest -q
```

Python 3.10+, no dependencies. Supply a previously saved JSON array with the documented [Hugging Face Jobs inspection structure](https://huggingface.co/docs/hub/en/jobs-manage#inspect-a-job). The example uses original inert data, including a completed job that spent 3.25 seconds waiting and 9.5 seconds running. One job appears only in the older snapshot; this does not prove that it was deleted. The tool's timestamps use timezone offsets and exact integer microseconds. If no start or finish timestamp is available, time values remain null.

Input is limited to 8 MiB and 10,000 jobs per snapshot. Malformed and misordered records exit 2 without a report. Reports omit commands, ENV values, secret names, owners, URLs and raw job IDs; deterministic SHA-256 job IDs are pseudonyms, not anonymity guarantees for guessable identifiers. The exact input digests support reproducibility. Keep the original exports private. JobTrace does not start, stop, poll, download or authenticate to a service and does not infer billable time. It covers inspection of exported records, not full distribution or managed execution.

**DS-CAP-06-07, Hugging Face model distribution and managed jobs**: initial support for offline job inspection. MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
