# TileFocusCrop v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Place a fixed-size image crop around a required subject region while minimizing missing pixels.

Supply [width, height, subject, grid]. Crop dimensions are positive integers. Subject is a nonempty in-bounds rectangle [left, top, right, bottom] with exclusive ends. Grid is a rectangular matrix of nonnegative integer sample counts. Each zero costs one repair. Return [rectangle, repair count] or [] if the crop cannot fit while retaining the entire subject. Ties prefer the nearest crop center to the subject center by squared distance, then lexicographically smallest coordinates. Column totals and a sliding horizontal sum use linear time in grid size and one row of auxiliary storage. Returns coordinates only. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, 1, [1, 0, 2, 1], [[0, 1, 1]]]`

Expected JSON output is `[[1, 0, 3, 1], 0]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
