# TileAspectCrop v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap

Select the largest exact-aspect crop within a missing-pixel budget.

Supply [aspect width, aspect height, repair budget, grid]. Aspect terms are positive integers. Budget and pixel sample counts are nonnegative integers. Each zero in the rectangular grid costs one repair. Return [rectangle, repairs] using [left, top, right, bottom] with exclusive ends. No fit returns [[], 0]. Ties favor fewer repairs then lexicographically smallest coordinates. A summed-area table counts holes. A feasible crop contains every smaller integer scale of the reduced ratio at the same corner, so binary search finds the largest feasible scale. Coordinates only. Reference https://pillow.readthedocs.io/en/stable/reference/Image.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, 1, 0, [[0, 1, 1], [1, 1, 1]]]`

Expected JSON output is `[[0, 1, 2, 2], 0]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
