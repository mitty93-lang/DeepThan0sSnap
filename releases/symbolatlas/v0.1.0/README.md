# SymbolAtlas v0.1.0

Build a navigable index of Python classes, functions, methods and nested definitions. The index records qualified names, definition type, decorator-inclusive line ranges, and exact checksums. Use a symbol ID to recover its original complete source lines without importing or running the module.

```sh
python symbolatlas.py index . example.py > atlas.json
python symbolatlas.py excerpt . atlas.json 'example.py:Library.hours@5'
```

Python 3.11+ standard library. The original example raises an exception on import; both operations still work because they parse syntax only. Repeated names receive distinct line-anchored IDs. If the source changes, regenerate its index; selection refuses a changed excerpt, changed source or mismatched ID. Directories, aliases, traversal and invalid Python syntax are rejected without a result. The index does not resolve calls, inheritance, dynamic attributes or imports. Excerpts contain original code, not anonymized text.

Verify with `python -m unittest -v` and rebuild with `python package.py ../SymbolAtlas.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
