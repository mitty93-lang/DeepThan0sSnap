# NotebookScrub v0.1.0

Make a separate review copy of a Jupyter notebook without carrying generated output along. The tool preserves source text and cell IDs while removing metadata, execution counts, attachments, and output records. A JSON receipt reports only removal counts and input/output hashes.

```sh
python notebookscrub.py example.ipynb review.ipynb
```

Python 3.11+; destination filesystem must support hard links for no-overwrite publication. Supports notebook formats 4.0–4.5. The original fixture has a code result, counter, metadata and an unused attachment; the three cell sources survive exactly. Source remains visible and is not anonymized. NotebookScrub will not alter source strings to remove secrets or embedded external links. It refuses Markdown attachment references instead of quietly breaking them, and refuses invalid cells, duplicate IDs and existing destinations. It does not open or execute the notebook. Review source before sharing the copy.

Verify with `python -m unittest -v` and rebuild with `python package.py ../NotebookScrub.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
