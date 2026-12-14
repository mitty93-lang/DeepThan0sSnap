# ContextPack v0.1.0
Turn a saved long document into an ordered context packet. Each chunk preserves whole paragraphs and the original UTF-8 bytes. Offsets and digests allow a reviewer or downstream tool to reconstruct the document exactly. ContextPack does not summarize, silently truncate, tokenize for a model, or execute text as instructions.

**Catalogue:** DS-CAP-01-03, Long-context inference. Additional offline long-document preparation; model execution and token verification are separate tasks. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Run `python contextpack.py document.txt --chunk-bytes 80 > packet.json` with Python 3.10+. Choose a byte budget, not a model token budget. JSON envelope and escaped encoding add their own bytes; the limit is applied to each raw text piece only. An empty line ends a block, with blank-line bytes retained in the preceding block. Chunks greedily fill in source order and never split a block. If one block exceeds the budget the entire operation rejects with exit 2 and no packet. Output contains exact source text; protect it like the original document. No provider, CLI model runtime or external call is used.

The original three-paragraph sample includes accented text and passes an independent reconstruction using `python oracle.py document.txt packet.json`. Verify `python -B -m unittest -v` and `sha256sum -c SHA256SUMS`; rebuild `python package.py ../rebuilt.zip`.
