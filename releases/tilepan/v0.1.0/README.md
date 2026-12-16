# TilePan v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Choose a full-height crop path across aligned frames with a cost for horizontal motion.

Supply [crop width, movement cost, frames]. Use a positive integer width fitting the grid and a nonnegative integer cost per pixel of horizontal movement. Frames are aligned rectangular grids of equal dimensions with nonnegative integer sample counts. Each zero inside a crop costs one. Return [total cost, zero-based left edges]. Ties favor the smallest final edge, then the smallest preceding edge recursively. Two directional passes minimize prior cost plus absolute distance. The tool returns coordinates for decoded coverage data. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, [[[1, 0], [1, 0]], [[0, 1], [0, 1]]]]`

Expected JSON output is `[1, [0, 1]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
