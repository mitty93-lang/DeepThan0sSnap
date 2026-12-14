# BatchJoin v0.1.0

Check that a saved Vertex AI batch output accounts for every requested row. BatchJoin joins local JSONL results to the original input on the configured key, then reports missing, failed, repeated and unexpected output rows without repeating input features or prediction payloads.

```sh
python batchjoin.py input.jsonl --key item_id --predictions predictions.jsonl --failures failures.jsonl
python -m unittest -q
```

Python 3.10+, no dependencies. Supply the input JSONL and up to 32 local output shards, each no more than 8 MiB, with no more than 20,000 total output rows. Successful and failed outputs are supplied separately. On Vertex AI the [InstanceConfig key field](https://docs.cloud.google.com/python/docs/reference/aiplatform/latest/google.cloud.aiplatform_v1.types.BatchPredictionJob.InstanceConfig) yields the output field `key`; failed rows in this profile also carry a nonzero `error.code`. Only bounded exact string or integer keys are accepted. The CLI uses exact JSON key identity, so 1 and "1" are distinct.

The original qualification fixture has four input rows, two successes, one error, one missing result and one unexpected key. Reports retain input line numbers, stable hashed keys, and capped status data. Key digests are not anonymization for guessable IDs. Payloads and error messages are not shown. Exit 0 means exactly one successful output per requested input and no extraneous rows; 1 emits findings; 2 rejects unreadable or malformed files. The software does not authenticate to Google Cloud, query live jobs or models, or confirm prediction quality.

**DS-CAP-06-03, Google Cloud managed and self-deployment routes**: initial offline keyed-result reconciliation for the managed Vertex AI batch prediction route. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
