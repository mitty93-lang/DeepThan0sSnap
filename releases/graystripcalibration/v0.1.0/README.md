# GrayStripCalibration v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find the smallest pixel tolerance supporting a target number of rows with contiguous grayscale matches.

Use rectangular left and right arrays of equal height 1 to 32, width up to 256 and integer pixels 0 to 255. Choose minimum and maximum inclusive overlap widths from 1 to 32 fitting both tiles. The shift radius is zero to min(8,height minus one). Compare the left suffix on row i with the right prefix on row i plus displacement. Each match lists width, displacement and an inclusive integer offset interval within −255 to 255. Add the offset to right pixels without clipping. A row votes if at least required consecutive pixel pairs have absolute residual at most tolerance. Set required to an integer from one to minimum. Set target to an integer from one through the image height. Binary search finds the least integer tolerance in 0–255 because increasing tolerance preserves all qualifying runs. At that tolerance return the maximum row count and all ties. Sliding extrema determine the offset interval for each run. The union within each row prevents duplicate votes.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[3, 9, 4]], "right": [[2, 0, 3]], "minimum": 3, "maximum": 3, "shift": 0, "target": 1, "required": 2}
```

Expected output

```json
{"tolerance": 4, "rows": 1, "matches": [[3, 0, 5, 5]]}
```
