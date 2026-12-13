# ModelLedger v0.1.0

ModelLedger gives SDK developers and platform operators one local endpoint to discover the models they maintain. Clients can see which models accept audio, images or text, select models for a supported protocol, and read published limits before making inference calls. Operators supply a versioned registry; the service never pulls in or runs model code. For catalogue objective **DS-CAP-03-03, Model discovery and machine-readable metadata**.

Model metadata stays on the operator's machine. The service returns only validated entries, supports conditional downloads, and has no Python package dependencies. Developers can inspect or extend the implementation without relying on a specific model provider.

Created under the direction of **Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC**.

## Quick start

Use Python 3.11 or newer. These commands use a POSIX shell:

```sh
python registry.py validate example.json
python registry.py export example.json > snapshot.json
export MODELLEDGER_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python registry.py serve example.json --port 8770 &
MODELLEDGER_PID=$!
curl --fail --retry 3 --retry-connrefused \
  -H "Authorization: Bearer ${MODELLEDGER_TOKEN}" \
  'http://127.0.0.1:8770/v1/models?input=audio&protocol=local'
kill "$MODELLEDGER_PID"
unset MODELLEDGER_TOKEN
```

This returns the PocketSphinx English acoustic model record from the included example. The example also includes the CMU Flite slt voice metadata. The bearer token is a local access secret, not a provider API key. Keep it out of the registry file and exports.

## Registry records

The input is a UTF-8 JSON file containing `{"version":1,"models":[...]}` (up to 2 MiB or 2,000 records). Each entry has a unique `id`, display `name`, `owned_by`, distinct `input_modalities` and `output_modalities`, a nonempty `protocols` map, and `provenance` containing a public HTTPS URL and a date. Add `context_window`, `max_output_tokens` or `effort` when the source documents them. `registry.py` defines the accepted modality and capability labels. The operator supplies and verifies the source information; the service does not fetch those URLs.

- `GET /v1/models` and `GET /models` return an object of type `list` with a deterministic, ID-sorted `data` array. Optional `input` and `protocol` filters combine with AND.
- `GET /v1/models/{id}` and `GET /models/{id}` return one exact ID. Missing resources return 404.
- Successful GET responses carry a representation-specific ETag. Matching `If-None-Match` returns 304 after authorization. Invalid queries return 400, missing or wrong tokens return 401, and mutations are not supported.
- The server binds to IPv4 loopback only, processes one connection at a time, does not log requests, and serves an in-memory snapshot. Restart it after updating the validated registry file.

## Verification and source

Run `python -m unittest -v`. The suite includes live CLI and HTTP checks. Use `sha256sum -c SHA256SUMS` and `python package.py /tmp/modelledger-rebuilt.zip` to verify and reproduce the archive with the same Python version. The [official model-list reference](https://api-docs.deepseek.com/api/list-models/) defines the discovery workflow. The implementation is independent; no provider code, credentials or model weights are shipped.
