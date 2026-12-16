# TileBox v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Preserve whole annotated rectangles across a crop sequence while minimizing motion and missing coverage.

Input [width, height, maximum holes per frame, aligned frames, anchors]. Dimensions are positive fitting integers, cap and pixel counts are nonnegative integers. Zero coverage is a hole. Each frame has one anchor, either null or an in-bounds zero-based [left,top,right,bottom] rectangle with exclusive right and bottom edges and positive area. The crop must contain the entire rectangle even across zero coverage. Output [maximum per-axis displacement, total holes, path of zero-based top-left coordinates] at the first feasible radius and every strict improvement. Tied paths prefer smaller coordinates from last frame backward. No feasible path gives [].

Reject positions excluding the anchor or exceeding the defect cap. Summed areas and sliding minima compute optimal paths at a fixed radius. Larger radii can only add paths, allowing binary search for the next decrease. Time O((1+output rows) P log(D+2)) for total pixels P and longest dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, 1, 0, [[[1, 1, 1]], [[1, 1, 1]]], [[0, 0, 2, 1], [1, 0, 3, 1]]]`

Expected JSON output is `[[1, 0, [[0, 0], [1, 0]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
