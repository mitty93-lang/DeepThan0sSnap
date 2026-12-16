# TileFrontier v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

List every motion allowance that improves total crop coverage, with a path for each choice.

Input [width, height, per-frame cap, frames]. Crop dimensions must fit the aligned rectangular grids and be positive integers. Counts and the cap are nonnegative integers. Zero coverage means a hole. Return [maximum per-axis step, total holes, path of zero-based [left,top] positions] rows at the smallest feasible radius and every strict improvement. Return [] if impossible. Tied paths favor smaller coordinates from last frame backward.

Sliding minima find the cheapest reachable predecessor and summed areas count holes. Exclude positions above the per-frame cap. Relaxing a movement bound cannot increase the optimum, so binary search finds the next strict decrease without scanning plateaus. Stop when the unconstrained minimum is reached. Time O((1+output rows) P log(D+2)) for P input pixels and longest dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 1, [[[1, 0]], [[0, 1]]]]`

Expected JSON output is `[[0, 1, [[0, 0], [0, 0]]], [1, 0, [[0, 0], [1, 0]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
