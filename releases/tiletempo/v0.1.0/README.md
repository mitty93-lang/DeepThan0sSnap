# TileTempo v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Find minimum-speed crop paths for irregularly timed frames with moving grids and hole ceilings.

Input [width, height, list of hole ceilings, aligned frames, rules, grids, ticks]. Supply one [horizontal stride, vertical stride, x offset, y offset] list per frame in order. Supply one nonnegative integer ceiling per frame. Enforce each separately while minimizing total holes. Strides are positive integers. Each integer offset is nonnegative and strictly below its stride. Top-left coordinates must equal their offsets modulo the respective strides. Give one strictly increasing nonnegative integer timestamp per frame. At integer speed r, each axis may move up to r times the elapsed ticks in pixels. Dimensions are positive fitting integers, ceilings and pixel counts are nonnegative integers. Zero coverage is a hole. Each frame has one rule [required rectangles, excluded rectangles]. Either list may be empty. Each entry is an in-bounds zero-based [left,top,right,bottom] rectangle with exclusive right and bottom edges and positive area. The crop must fully contain every required rectangle and avoid every pixel of every excluded rectangle. Conflicting requirements yield no path. Touching edges are allowed. The tool plans coordinates only and does not modify the input. Output [maximum per-axis speed rounded up, total holes, path of zero-based top-left coordinates] at the first feasible speed and every strict improvement. Tied paths prefer smaller coordinates from last frame backward. No feasible path gives [].

Apply the current frame’s offsets before comparing pixel coordinates with the previous frame. Mark off-grid origins infeasible before propagating the path costs. For each required rectangle, intersect allowed horizontal starts with [right minus width, left] inclusive, and apply the same construction vertically. An excluded rectangle blocks crop starts from left minus crop width plus one through right minus one, and similarly vertically. Clip those ranges and add their four signed corners to a difference grid. Two prefix scans recover overlap counts. Reject positions intersecting any exclusion or exceeding the defect cap. Summed areas and sliding minima compute optimal paths at a fixed speed. Larger speeds can only add paths, allowing binary search for the next decrease. Time O((1+output rows) (P+Z) log(D+2)) for total pixels P, total rectangles Z and longest dimension D. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop This covers coordinate planning only. A future extension could handle acceleration bounds.

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, [0, 0], [[[1, 0, 0]], [[0, 0, 1]]], [[[], []], [[], []]], [[1, 1, 0, 0], [1, 1, 0, 0]], [3, 5]]`

Expected JSON output is `[[1, 0, [[0, 0], [2, 0]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
