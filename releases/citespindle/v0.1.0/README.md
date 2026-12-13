# CiteSpindle v0.1.0

**Catalogue: DS-CAP-05-02, Multi-step search, page fetch and URL reading.**

## About

CiteSpindle helps researchers turn questions and article links into a small, auditable reading packet. It searches English Wikipedia, reads exact revisions, and follows one round of related article links that match terms the user names. Each excerpt carries a stable revision link and license credit. Reasoning systems, researchers and editors can use the packet as cited context without relying on a hosted AI search API. The code is MIT and all network requests go to the public Wikimedia REST API.

## Verified quick start

Use Python 3.11+ and a network able to reach English Wikipedia. From the extracted package:
```sh
python citespindle.py plan.json > evidence.json
python -m unittest -q
```
The example searches for Greenwich Mean Time, reads the supplied article and then reads the linked Royal Observatory article. The Royal Observatory record identifies the exact parent revision that provided the link. Examine `sources`, `searches` and `failures` in the output. Citations point to the revision actually read, even after the article is edited.

Plans take up to three `queries` and three direct English Wikipedia article `urls`, plus up to five `follow_terms`. Use `results_per_query` (1–3), `max_pages` (1–8) and `excerpt_chars` (60–240). Direct URLs and search matches are read before the one-hop follow-up list, so leave room in the page budget. The tool extracts plain text and never follows off-site links or instructions inside a page. It reports failed reads rather than inventing citations. Exit codes: 0 for a packet with sources and no failed requests, 1 for a partial or empty result, 2 for an invalid plan.

Compatible source: [MediaWiki REST API reference](https://www.mediawiki.org/wiki/API:REST_API/Reference). This release implements search and revision reading for English Wikipedia, without arbitrary URL fetches or generated answers from a hosted model. Wikipedia excerpts remain under the article's published attribution terms; the output includes the original license and author-history link via its revision citation.

**Created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.**
