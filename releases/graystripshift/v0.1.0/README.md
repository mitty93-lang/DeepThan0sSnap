# GrayStripShift v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Jointly estimate vertical displacement, horizontal overlap and brightness offset for grayscale tiles.

Use left and right rectangular matrices of equal height from 1 to 128, widths up to 2048, with integer samples from 0 through 255. Search overlap widths minimum through maximum (1 to 128, within both images). shift is the maximum absolute row shift, 0 through 8 and less than the height. Positive shift d compares left row i with right row i+d. Ignore unmatched rows. Compare the last k left columns with the first k right columns. Return all minimizing [width, shift, low, high] matches. Add any integer from low to high to the right intensities without clipping. The two middle sorted differences minimize absolute error. Compare means exactly since the sample count varies. Small overlaps can yield accidental ties. Use known geometric limits.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[4, 5], [7, 9]], "right": [[1, 8], [3, 4]], "minimum": 2, "maximum": 2, "shift": 1}
```

Expected output

```json
{"matches": [[2, 1, 1, 1]], "error": "0"}
```
