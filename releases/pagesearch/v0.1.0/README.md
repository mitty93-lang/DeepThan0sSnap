# PageSearch v0.1.0

Find relevant pages in a collection of saved HTML without uploading the collection. Index explicit UTF-8 HTML files, then run keyword queries on the saved index. Each result gives a ranked score, matched words, page-relative identity, source SHA-256 and a nearby excerpt. Works from Python 3.11 onward with no packages.

```sh
python pagesearch.py index . garden.html barrel.html bed.html > saved-index.json
python pagesearch.py search saved-index.json garden --limit 5
```

The three sample pages are original editorial fixtures. The garden page ranks above the decorative bed because the word occurs more frequently in its short text. The searchable view skips the head, scripting, style, templates, SVG, iframes, navigation and footer. HTML is parsed as text, not rendered, executed, or fetched. It does not evaluate CSS visibility. Search scores are Okapi BM25 with k1=1.2, b=0.75 and nonnegative IDF; Unicode letter/number tokens are matched without stemming. Ties sort by page label. The index stores extracted text: treat it like the input, not an anonymized shareable file. Relative input paths may not escape the supplied root. Invalid input exits 2 before producing a JSON result.

Verify with `python -m unittest -v` and rebuild with `python package.py ../PageSearch.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
