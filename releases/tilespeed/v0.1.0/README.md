# TileSpeed v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Track a crop through aligned frames under separate horizontal and vertical speed limits.

Supply [width, height, maximum horizontal step, maximum vertical step, frames]. Positive integer crop dimensions must fit every aligned rectangular coverage grid. Step limits and pixel counts are nonnegative integers. Minimize missing pixels (zero counts) over the whole path. Return [total missing, list of [left, top] coordinates]. Ties favor the smallest last coordinate, then the preceding coordinates in reverse order. Sliding minimum queues over rows and columns find the cheapest reachable predecessor in a rectangle. Summed-area tables compute crop costs. Time is linear in all input pixels. Zero limits enforce a stationary crop. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 1, 0, [[[1, 0], [0, 0]], [[0, 1], [0, 0]]]]`

Expected JSON output is `[0, [[0, 0], [1, 0]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
