# TileGuard v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Minimize total crop holes while enforcing a hard per-frame defect ceiling and movement bounds.

Input [width, height, dx, dy, cap, aligned coverage frames]. Use positive crop dimensions and nonnegative integer limits and pixel counts. Zero coverage is a hole. Each crop must have at most cap holes. A move may change x by at most dx and y by at most dy. Return [total holes, list of zero-based [x,y] top-left positions] or [] if no path is feasible. Equal totals prefer lexicographically smaller positions starting from the last frame. A summed-area table counts holes, and two sliding minimum passes select the best reachable predecessor. Infinite cost excludes violating crops. Time is linear in input pixels. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 1, 0, 0, [[[1, 0]], [[0, 1]]]]`

Expected JSON output is `[0, [[0, 0], [1, 0]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
