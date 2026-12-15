# TileBlend v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Reassemble overlapping grayscale image scanlines. Input [width, list of [zero-based offset, pixels]]. Overlaps use the mean. Uncovered pixels return null.

Python 3.10+ standard library. PowerShell example from this folder

    '[2, [[0, [2, 4]], [1, [10]]]]' | python main.py
    python test.py

Expected JSON output

    [2, 7]

See cases.json for input/output pairs. A null expected result means invalid input and exit code 1. Offline Python utility for DeepThan0sSnap.

## Qualification

Engineering source commit `e1887f70d44accb7e0f91947c16952459fa09d8f`. Run `python -m unittest -v` from this folder. Build a byte-identical archive with `python package.py OUTPUT.zip`. The fixtures are synthetic.

Input fragments must already be spatially aligned. This utility averages supplied integer grayscale samples and reports missing pixels as null.
