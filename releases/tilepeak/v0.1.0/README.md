# TilePeak v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Minimize the worst single-frame crop defect under horizontal and vertical movement limits.

Input [width, height, dx, dy, frames]. Each aligned rectangular frame contains nonnegative integer coverage counts. Zero marks a hole. Crop dimensions must be positive integers and fit. Nonnegative integer dx and dy limit each move independently. Output [lowest possible peak hole count, [x,y] path] with zero-based top-left coordinates. For each endpoint, extend the predecessor with lowest peak so far, breaking ties by x then y. Apply the same ordering to the last frame. Taking a maximum with today's holes is monotone, so discarding worse prefixes preserves optimality. Sliding minima and summed areas take linear time in input pixels. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 1, 0, 0, [[[1, 0]], [[0, 1]]]]`

Expected JSON output is `[1, [[0, 0], [0, 0]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
