# BookSpine v0.1.0

Turn a saved EPUB into a plain-text reading copy that follows its declared chapter order, independently of archive filenames. Use it to review public or authorized local ebook materials without a rendering engine.

```sh
python bookspine.py library.epub > library.txt
```

Python 3.11+ standard library. The original demo has two linear chapters whose ZIP order is reversed; the navigation entry is non-linear and omitted. Inline text and Unicode survive, while scripts, styling, media, and explicitly hidden elements are skipped. A non-XHTML chapter is rejected unless you explicitly add `--skip-non-xhtml`. Malformed input and out-of-archive links exit 2 without a reading copy. BookSpine does not render CSS, remove DRM, open resources, or access a network. It supports a single package document and local UTF-8 XHTML spine items.

Run `python -m unittest -v` to verify. Regenerate the original fixture with `python make_example.py` and rebuild the ZIP with `python package.py ../BookSpine.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
