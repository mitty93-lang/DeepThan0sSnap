# TileAllowance v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Find minimum crop motion under both a per-frame hole limit and a total hole budget.

Supply [width, height, per-frame cap, total budget, frames]. Each aligned rectangular grid contains nonnegative integer counts and zero means a hole. Use fitting positive integer dimensions and nonnegative integer limits. Output [smallest maximum per-axis displacement, total holes, list of zero-based top-left [x,y] coordinates] or [] if infeasible. At the winning displacement minimize total holes and then prefer smaller coordinates from the last frame backward.

A summed-area table counts holes. Sliding minima find cheapest reachable predecessors, excluding crops over the frame cap. The cheapest total at a given radius cannot increase as the radius grows, so binary search is exact under the aggregate budget. Runtime O(P log(D+2)) for total pixels P and maximum dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 1, 0, [[[1, 0]], [[0, 1]]]]`

Expected JSON output is `[1, 0, [[0, 0], [1, 0]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
