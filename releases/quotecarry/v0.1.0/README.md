# QuoteCarry v0.1.0
QuoteCarry helps an editor carry reviewed quotation references into a refreshed, saved research packet. It first verifies the old QuoteTrace lock and then looks for the exact approved byte range in the one replacement revision that the editor named. It offers a new candidate lock only if every reference occurs once and the retrieval stage still agrees. It reports byte offsets without repeating the captured quotes.

```sh
python -B quotecarry.py previous.json manifest.json candidate.json policy.json
python -B -m unittest -q
```

The example uses original illustrative prose and invented revision IDs. A UTF-8 phrase shifts to byte range [18,31) and verifies again under the candidate lock. Copy the proposed manifest only after checking that the new revision, source identity, context and parent references make sense for the claims. The tool does not infer source equivalence, account for Unicode normalization or rewritten quotes, interpret captured source instructions, or contact the source website. Packet capture failures are surfaced separately; a byte match is not evidence of a complete search or a claim's truth. Use separately approved old-manifest and replacement-packet SHA-256 pins. Exit 0 candidate proposed, 1 ambiguous/missing or changed retrieval stage, 2 invalid input or old approval. Python 3.10+; rebuild via `python -B package.py rebuilt.zip`.

Catalogue **DS-CAP-05-02 — Multi-step search, page fetch and URL reading**; downstream of [QuoteTrace](https://github.com/mitty93-lang/DeepThan0sSnap/tree/4d73a86a1fa811b7c3eb40556059facb31911388/releases/quotetrace/v0.1.0), included unchanged under MIT. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
