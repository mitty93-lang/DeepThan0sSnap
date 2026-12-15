# NoteAnchor v0.1.0

Export the main text and its footnotes from a saved Word document into a standalone HTML reading copy. Each numbered reference links to its note, and each note links back to the paragraph reference. Note order follows first reference, independent of the source IDs or stored note order.

```sh
python noteanchor.py library.docx > reading.html
```

Python 3.11+ standard library. This intentionally reads simple Transitional DOCX narrative paragraphs and their standard footnote part. Tables, headings/styles, tracked revision behavior, images, embedded objects, external links and endnotes are not reproduced. Read it as an extraction, not a visual duplicate. Content becomes escaped text and never loads remote resources. Invalid, external, duplicate or unresolved footnote definitions exit 2 with no reading copy. The original sample contains two notes whose numeric/source order differs from reference order.

Verify with `python -m unittest -v`, regenerate the original demo with `python make_example.py` and rebuild using `python package.py ../NoteAnchor.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
