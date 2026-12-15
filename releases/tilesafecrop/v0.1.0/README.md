# TileSafeCrop v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Find the largest rectangular image crop with complete pixel coverage.

Input is a nonempty rectangular grid of nonnegative integer sample counts. Return [left, top, right, bottom] for the maximum-area rectangle containing only positive counts, or [] if none. Right and bottom are exclusive. Ties use lexicographic coordinate order. Each row updates heights of consecutive covered pixels. A monotone stack considers maximal spans at every limiting height in linear time per row. Input is a decoded coverage grid. Coordinate reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[[1, 1, 0], [1, 2, 1]]`

Expected JSON output is `[0, 0, 2, 2]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
