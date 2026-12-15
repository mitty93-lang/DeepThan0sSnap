# TileBlend v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Reassemble overlapping grayscale image scanlines. Input [width, list of [zero-based offset, pixels]]. Overlaps use the mean. Uncovered pixels return null.

Python 3.10+ standard library. PowerShell example from this folder

    '[2, [[0, [2, 4]], [1, [10]]]]' | python main.py
    python test.py

Expected JSON output

    [2, 7]

See cases.json for input/output pairs. A null expected result means invalid input and exit code 1. Offline engineering candidate for DeepThan0sSnap.
