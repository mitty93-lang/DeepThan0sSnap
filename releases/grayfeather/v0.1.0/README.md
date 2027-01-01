# GrayFeather v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Blend aligned grayscale tile overlaps with reproducible integer rounding.

Supply left and right rectangular grayscale matrices of equal height (1 to 1024) and width up to 2048 each. Samples must be integers from 0 to 255. Set overlap to a positive integer k no larger than either width. The last k columns of left align with the first k of right. At zero-based overlap offset i, the right weight is (i+1)/(k+1). The left weight is its complement. Round once to nearest with halves up. Outer pixels are unchanged. Inputs must already be registered and use the same intensity scale. Blending works in the supplied sample space.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[7, 0, 0]], "right": [[90, 90, 8]], "overlap": 2}
```

Expected output

```json
{"pixels": [[7, 30, 60, 8]]}
```
