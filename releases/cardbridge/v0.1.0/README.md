# CardBridge v0.1.0

Build searchable, machine-readable metadata from model cards you already have. The tool reads reviewed local Markdown and validates each source hash before copying a selected set of declared fields. Missing declarations are reported rather than inferred.

```sh
python -m pip install -r requirements.txt
python cardbridge.py . roster.json > local-index.json
```

Python 3.11+ and PyYAML 6.0.3. List each reviewed card’s model ID, filename and SHA-256 in the roster. The parser accepts a bounded subset of YAML front matter and refuses duplicate keys, explicit tags, anchors, aliases and invalid fields. It records declared license, pipeline tag, library, languages, tags, datasets and base models; not Markdown body text. “Declared” does not confirm reuse rights or verify weights. A card lacking front matter remains in the registry with explicit missing declarations. No provider calls, Markdown rendering, model downloads or remote code execution.

Verify with `python -m unittest -v`; rebuild with `python package.py ../CardBridge.zip`. The two sample cards are original metadata fixtures, not released models.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
