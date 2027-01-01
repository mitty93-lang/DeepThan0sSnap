# GrayStripSupport v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Measure how a minimum shared row count changes grayscale tile alignment.

Use left and right rectangular grayscale arrays of equal height 1–128, widths up to 2048 and integer pixels 0–255. Choose minimum and maximum inclusive overlap widths from 1 to 128 fitting both tiles. The shift radius is 0 to min(8,height minus one). Set min_rows from 1 to height. Compare the left suffix on row i with the right prefix on row i plus displacement. Each fit reports minimum mean absolute error and all matches as width, displacement, low and high inclusive additive corrections to the right tile. The median interval minimizes absolute deviations without clipping. Rows lists shared heights for constrained matches in order. Lower residuals on smaller overlaps need not imply better alignment.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[0], [2]], "right": [[0], [0]], "minimum": 1, "maximum": 1, "shift": 1, "min_rows": 2}
```

Expected output

```json
{"original": {"matches": [[1, -1, 2, 2], [1, 1, 0, 0]], "error": "0"}, "constrained": {"matches": [[1, 0, 0, 2]], "error": "1"}, "rows": [2]}
```
