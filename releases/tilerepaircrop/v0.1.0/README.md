# TileRepairCrop v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Find the largest image crop within a specified budget of uncovered pixels.

Supply [budget, grid]. Use a nonnegative integer budget and a rectangular matrix of nonnegative integer sample counts. Each zero costs one repair. Return [rectangle, repairs needed], using [left, top, right, bottom] with exclusive ends. An empty result is [[], 0]. Among maximum areas prefer fewer repairs, then lexicographically smaller coordinates. The scan accumulates column costs for each row band and shrinks the left edge until the budget holds. Runtime is quadratic in height and linear in width. This identifies a crop without inventing pixel values. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, [[1, 0], [1, 1]]]`

Expected JSON output is `[[0, 0, 2, 2], 1]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
