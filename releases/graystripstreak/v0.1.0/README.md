# GrayStripStreak v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Align grayscale strips using contiguous runs of matching pixels under an additive brightness correction.

Use rectangular left and right arrays of equal height 1 to 128, width up to 2048 and integer pixels 0 to 255. Choose minimum and maximum inclusive overlap widths from 1 to 128 fitting both tiles. The shift radius is zero to min(8,height minus one). Compare the left suffix on row i with the right prefix on row i plus displacement. Each match lists width, displacement and an inclusive integer offset interval within −255 to 255. Add the offset to right pixels without clipping. A row votes if at least required consecutive pixel pairs have absolute residual at most tolerance. Set required to an integer from one to minimum and tolerance to an integer from zero to 255. Sliding extrema give the allowable offset interval per window. Merge intervals within each row to avoid counting it twice. Return all settings with maximum positive row support. Wider strips permit more windows.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[3, 9, 4]], "right": [[2, 8, 3]], "minimum": 3, "maximum": 3, "shift": 0, "tolerance": 0, "required": 2}
```

Expected output

```json
{"rows": 1, "matches": [[3, 0, 1, 1]]}
```
