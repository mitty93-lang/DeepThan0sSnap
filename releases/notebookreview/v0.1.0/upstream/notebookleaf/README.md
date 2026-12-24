# NotebookLeaf v0.1.0
Create a portable HTML reading copy from a saved notebook with stable cell identifiers. Select the narrative cells you want, order them explicitly, and keep their text while leaving code cells, kernel controls, outputs and attachment data behind. This is useful when someone needs to read notes without receiving the runnable notebook.

**Catalogue:** DS-CAP-04-02, Desktop and local-file agent workflows. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

With Python 3.10+ run `python notebookleaf.py session.ipynb review.json > reading-copy.html`. The selection JSON pins an exact notebook SHA-256; use a reviewed digest and explicit cell IDs, not arbitrary notebook instructions. The program accepts the documented subset of notebook version 4: cells with unique IDs and selected Markdown source as text or a list of strings. It prints escaped literal Markdown rather than interpreting the markup; snippets and links are inert, no attachments or network requests are made, and the file has a restrictive content policy. Users still need to review note text before sharing it. Exit 0 emits complete HTML; 2 emits no HTML for a wrong pin, mismatched or non-narrative selection, or invalid data. Redirect to a new path if you need to preserve an existing reading copy.

The original workshop fixture has two chosen notes, an unchosen draft and a code cell. It exports the two notes in review order and preserves angle brackets as text. Verify with `python oracle.py reading-copy.html` for that fixture, `python -B -m unittest -v`, and `sha256sum -c SHA256SUMS`.
