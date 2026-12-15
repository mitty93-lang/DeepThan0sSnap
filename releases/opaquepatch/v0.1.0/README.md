# OpaquePatch v0.1.0

Cover explicitly selected regions of a saved PNG with an opaque color. The tool writes a verified copy, strips source metadata and preserves decoded upright RGBA pixels outside the regions. It does not detect sensitive material, and cannot remove information outside boxes you review.

```sh
python -m pip install -r requirements.txt
python opaquepatch.py swatch.png plan.json review.png
```

Python 3.11+ and Pillow 13.0.0. Requires a destination filesystem supporting hard links. Give the exact source SHA-256, an opaque RGB color, and zero-based half-open upright pixel boxes (after EXIF orientation). The original calibration fixture deliberately overlaps two boxes: seven pixels are covered, five outside pixels are unchanged, and the embedded text metadata does not transfer. The output is unprofiled decoded RGBA, not a color-managed visual rendering. Existing destination, malformed image or invalid plan exits 2 without publishing a new image. The source remains untouched; review the output before sharing.

Verify with `python -m unittest -v` and rebuild with `python package.py ../OpaquePatch.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
