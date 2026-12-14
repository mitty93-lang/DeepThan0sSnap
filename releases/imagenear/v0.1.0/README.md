# ImageNear v0.1.0
Find a picture in a saved local collection using its visual layout rather than titles or tags. The tool takes an explicit manifest and approved local PNGs, lists exact-file copies first, then ranks approximate grayscale-layout matches. This is useful for locating resized copies of simple charts and visual assets without uploading them.

**Catalogue:** DS-CAP-05-01, Web and image search. This increment implements local image-by-example retrieval. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

Python 3.10+ and separately installed Pillow 10+ are required. The qualified local environment used Pillow 13.0.0. Generate the original in-package chart pictograms and try:

    python sample.py demo
    python imagenear.py demo/demo.json
    python imagenear.py demo/no-match.json

Use a manifest next to regular PNG files with simple basenames, a query, an archive list, and a threshold of 0–64 differing hash bits. Images are grayscale-composited on white, reduced to 8×8 by block averaging, and each value compared with the mean; approximate candidates differing more than 5% by the defined aspect comparison are excluded. Exit 0 results, 1 no matches, 2 malformed inputs. A candidate is not proof of identity: contrast reversal, rotation, cropping, uniform images and fine details can defeat or collide with this low-resolution method. Review results before acting. No web crawling, network calls, generated output images, or file mutation occur in search.

Verify `python -B -m unittest -v`; the bundled `oracle.py` checks an actual saved report from the original chart fixture. Rebuild with `python package.py ../rebuilt.zip`.
