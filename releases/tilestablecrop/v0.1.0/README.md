# TileStableCrop v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Choose one fixed image crop that minimizes the worst missing-pixel count across aligned frames.

Supply [width, height, frames] with positive integer crop dimensions and one or more rectangular grids of nonnegative integer sample counts. All frames use identical dimensions and alignment. Each zero is one missing pixel. Return [rectangle, worst frame count, total count] with exclusive right and bottom edges. Minimize worst count, then total, then [left, top, right, bottom] in lexicographic order. An oversized crop returns []. A sliding column sum computes all placements in one pass per frame. Input is decoded coverage data. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, [[[0, 1]], [[1, 1]]]]`

Expected JSON output is `[[1, 0, 2, 1], 0, 0]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
