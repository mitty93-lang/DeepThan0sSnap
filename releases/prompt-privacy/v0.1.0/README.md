# PromptPrivacy v0.1.0

## About

PromptPrivacy checks text before it enters or leaves a model integration. Application developers can redact common email addresses, stop a batch from forwarding a number that matches a payment-card pattern, or hold text containing a configured phrase. It produces a machine-readable decision and rule IDs. It works locally, so prompts and responses do not go to a separate review provider.

**DS-CAP-05-04: Model safety checks**  
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.11+ from the extracted package:

```sh
python prompt_privacy.py policy.json example.jsonl --emit-text
```

The example removes the contact address, holds the internal draft for review, and passes the third record. Exit 1 is expected because one record is held. Omit `--emit-text` to produce decisions only.

## Policy and integration

Each JSONL row carries a unique opaque `id`, a direction (`input` or `output`), and a text value. A policy defines an ID and rules with unique IDs, scope (`input`, `output`, `both`), and an action (`redact`, `review`, `refuse`).

- `email` recognizes common ASCII email addresses. `payment_card` recognizes separated number candidates with a valid checksum; it does not validate a real account. Both can redact matches.
- `literal` matches whole phrases after Unicode compatibility normalization, case folding and whitespace normalization. It supports review or refuse. Rule patterns are fixed; the policy supplies no regular-expression code.
- A matching refusal takes precedence over review, which takes precedence over redaction. Held and refused records never return their original text. Attach the metadata to your application logs, not the input file. Only forward approved or redacted rows after checking their individual actions.
- Exit 0 means the batch has no review or refusal, 1 means at least one item is held or refused, and 2 means invalid input. The policy digest identifies the applied policy version. Maximum: 4 MiB, 5,000 records, 64 KiB per record, 100 rules.

The [provider’s safety documentation](https://api-docs.deepseek.com/guides/safety/) defines upstream refusal behavior. PromptPrivacy is an independent application-side rule check; it does not call a model or replace upstream moderation. Test the rules with your inputs before handling sensitive records.

`python -m unittest -v` exercises the packaged CLI and detectors. Verify files with `sha256sum -c SHA256SUMS`. Original code: MIT.
