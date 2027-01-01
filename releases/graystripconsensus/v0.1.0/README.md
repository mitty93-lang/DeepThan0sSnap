# GrayStripConsensus v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find overlapping grayscale strips with the greatest number of entire rows in agreement after brightness adjustment.

Use rectangular left and right arrays of equal height 1 to 128, width up to 2048 and integer pixels 0 to 255. Choose minimum and maximum inclusive overlap widths from 1 to 128 fitting both tiles. The shift radius is zero to min(8,height minus one). Compare the left suffix on row i with the right prefix on row i plus displacement. Each match lists width, displacement and an inclusive integer offset interval within −255 to 255. Add the offset to right pixels without clipping. A row votes once if every overlapping pair differs by at most tolerance (integer 0 to 255). Intersect the allowable intervals within a row and accumulate votes across rows. Zero votes returns no matches. Narrow overlaps may be favored.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[2, 3], [4, 5]], "right": [[1, 2], [3, 4]], "minimum": 2, "maximum": 2, "shift": 0, "tolerance": 0}
```

Expected output

```json
{"rows": 2, "matches": [[2, 0, 1, 1]]}
```
