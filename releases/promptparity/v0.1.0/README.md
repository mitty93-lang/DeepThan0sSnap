# PromptParity v0.1.0

PromptParity compares two exported prompt encodings before a runtime or client change ships. It tells you whether the same prompt, model revision, tokenizer and output budget are still represented, and where token IDs first diverge. It reports counts, ranges and hashes without printing the prompt or token IDs.

`python3 promptparity.py before.json after.json`

The sample is illustrative: one token is replaced by two and the vector keeps a shared one-token beginning and two-token ending. Use your own RecipeCheck-compatible JSON exports. Capture both with RecipeCheck's `--emit` option if you want exact input verification and token-ID comparison. Summary-only captures report missing evidence. Differences use zero-based half-open ranges and hash unsigned 32-bit big-endian token IDs. Tokens from different tokenizer digests are not treated as directly comparable. Exit 0 means the two supplied encodings and budget configurations match and both fit, 1 means findings, and 2 means malformed or inconsistent capture.

Fit uses the recorded prompt size, output reservation and context capacity. This verifier checks the supplied capture's internal consistency, including its emitted text hash; it does not prove that a running tokenizer generated those IDs or that a service evaluated them. Keep full input captures private where their prompts or tokens are sensitive.

This release extends DS-CAP-07-04, Prompt encoding and model-specific runtime recipes, and consumes the local output of [RecipeCheck](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/recipe-check/v0.1.0). It does not start inference or require credentials.

Run `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild using `python3 package.py ../rebuilt.zip`.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
