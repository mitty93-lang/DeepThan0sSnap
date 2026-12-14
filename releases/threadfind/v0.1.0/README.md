# ThreadFind v0.1.0
Find an exchange you remember across a set of saved chat exports. ThreadFind searches explicitly selected ThreadHarbor-format local JSON files and returns original exchange numbers plus the speaker. The default report contains only references; add `--include-text` to return the matching message. You can exclude whole reviewed exchanges before searching.

**Catalogue:** DS-CAP-02-01, Consumer chat across web and mobile. Additional offline search of saved conversations, not a browser integration or a chat service. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Python 3.10+:

    python threadfind.py manifest.json "maps panel" --role assistant
    python threadfind.py manifest.json "maps panel" --role assistant --include-text

List approved portable JSON basenames and original one-based exchange numbers to omit. Each file alternates user and assistant turns, as in ThreadHarbor exports. Search requires all tokens to appear in the same message after normalization and case folding. It does not expand query terms or read embedded content. Optional text can still be sensitive: use reports locally and review them before sharing. Exit 0 matches, 1 no match, 2 invalid input. No browser profiles, inference, writes, provider access or chat sync.

The original exhibit and desk fixtures produce one saved matching message at exhibit exchange 1. An explicitly excluded illustrative draft does not appear even with text enabled. Verify with `python -B -m unittest -v`, `sha256sum -c SHA256SUMS`, and rebuild `python package.py ../rebuilt.zip`.
