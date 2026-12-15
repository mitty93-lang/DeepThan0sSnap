# TileHoleBoxes v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Locate four-connected gaps in a rectangular image coverage map.

Supply a nonempty rectangular matrix of nonnegative integer pixel sample counts. For each connected zero region, return [left, top, right, bottom, pixel count] in row-major discovery order. Right and bottom are exclusive. Diagonal contact keeps regions separate. Rectangles may include covered pixels. Input is a decoded coverage map. Image decoding remains a separate step. Coordinate reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[0, 0, 1], [0, 1, 0]]`

Expected JSON output is `[[0, 0, 2, 2, 3], [2, 1, 3, 2, 1]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
