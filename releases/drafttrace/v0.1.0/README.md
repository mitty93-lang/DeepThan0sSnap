# DraftTrace v0.1.0

Turn a draft claim list and local source snapshots into an evidence review. DraftTrace locates exact citations, highlights unsupported or ambiguous references, and provides a standalone review page. A reviewer can inspect the claimed text beside the cited passage and line number without uploading a document.

**Audience:** research teams and technical writers reviewing assistant-generated drafts or internal reports. The open tool makes the location checks inspectable and independent of the system that drafted the claims.

## Quick start

Python 3.10+; no third-party dependencies.

```sh
python drafttrace.py example/claims.json example/sources
python drafttrace.py example/claims.json example/sources --format html > review.html
python -m unittest -q
```

Open the HTML file in any browser. The supplied example has two located claims (source lines 2 and 3) and one missing Sunday-parking citation. Add `--require-all` to return 1 when the report contains a gap; invalid input returns 2 with no report. Valid input returns 0 without that option.

## Supply your own evidence

Use one UTF-8 file for each source, named `<source-id>.txt`. Each declared source records its title and exact byte SHA-256. Use an independently recorded digest to detect text changes. Claims have a stable ID, claim text and zero to eight citations, each with `source`, `exact`, and optional directly adjacent `prefix` and `suffix`. IDs use letters, digits, dots, underscores or hyphens with an alphanumeric first character. See the complete [example manifest](example/claims.json).

The matcher uses the [W3C Text Quote Selector pattern](https://www.w3.org/TR/annotation-model/#text-quote-selector), without claiming full annotation-model compliance. It normalizes CRLF and CR to LF after hashing raw bytes, then matches verbatim case-sensitive text. Character offsets are zero-based Unicode code points, end-exclusive; line numbers are one-based. Context can disambiguate repeats. Ambiguous, missing, modified, excessive-match, and uncited claims remain in the report as evidence gaps. Limits: 16 source files, 100 claims, 1 MiB per input and 10,000 potential match positions per citation.

A located quote is ready for human review, not proof the claim follows from it or the document is authentic. Review HTML escapes all user text and has no scripts or external resources. Operates only on local inputs; it does not retrieve sources, call a model, execute code, or run an autonomous agent loop.

Catalogue: **DS-CAP-04-03, Research, coding and agent-loop workflows**, initial coverage of evidence-linked research-draft review. Credit: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT license.
