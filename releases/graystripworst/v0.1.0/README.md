# GrayStripWorst v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Minimize the worst grayscale seam discrepancy and break ties by mean absolute error.

Use left and right rectangular grayscale arrays of equal height 1–128, widths up to 2048 and integer pixels 0–255. Choose minimum and maximum inclusive overlap widths from 1 to 128 fitting both tiles. The shift radius is 0 to min(8,height minus one). Compare the left suffix on row i with the right prefix on row i plus displacement. Each match lists width, displacement and an integer correction added to the right tile without clipping. Only the floor and ceiling of the midpoint of the extreme signed pixel differences can minimize the largest absolute residual. All ties after mean error comparison are included. Small overlaps can fit spuriously well.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[0, 0, 6]], "right": [[0, 0, 0]], "minimum": 3, "maximum": 3, "shift": 0}
```

Expected output

```json
{"worst": 3, "mean": "3", "matches": [[3, 0, 3]]}
```
