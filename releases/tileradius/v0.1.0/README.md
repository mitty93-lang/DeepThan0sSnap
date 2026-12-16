# TileRadius v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Find the smallest motion allowance that keeps every crop below a supplied defect ceiling or at it.

Input [width, height, maximum holes per frame, frames]. Use positive integer dimensions fitting all frames and a nonnegative integer cap. Frames are aligned rectangular grids of nonnegative integer coverage counts. A zero is a hole. Return [minimum largest per-axis movement, minimum total holes at that movement, list of zero-based [x,y] top-left coordinates]. Return [] if infeasible. Ties favor smaller coordinates from the last frame backward.

A larger radius can only add reachable positions. Binary search therefore finds the minimum feasible Chebyshev movement radius. Each query uses summed areas and sliding minima over predecessors, discarding crops above the cap. A stationary optimum returns immediately. Runtime O(P log(D+2)) for total pixels P and longest dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 0, [[[1, 0, 0]], [[0, 0, 1]]]]`

Expected JSON output is `[2, 0, [[0, 0], [2, 0]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
