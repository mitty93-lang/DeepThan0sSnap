# TileTrack v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Track a rectangular crop in two dimensions while balancing missing pixels against motion.

Supply [width, height, movement cost, frames]. Positive crop dimensions must fit the aligned rectangular grids of nonnegative integer sample counts. A zero costs one. Each horizontal or vertical pixel of movement costs the given nonnegative integer. Return [total cost, list of [left, top] positions]. Prefer the smallest final coordinate on ties, then preceding coordinates recursively. Row and column distance passes minimize Manhattan transition costs. Summed-area tables count holes. Runtime is linear in all input pixels. Output is crop coordinates for decoded coverage data. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 0, [[[1, 0], [0, 0]], [[0, 0], [0, 1]]]]`

Expected JSON output is `[0, [[0, 0], [1, 1]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
