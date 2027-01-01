# GrayStripBias v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Estimate grayscale overlap and uniform brightness offset together using exact median intervals.

Input left and right are rectangular grayscale matrices of equal height up to 256 and widths up to 2048 with integer samples from 0 to 255. Search inclusive integer widths minimum through maximum from 1 to 512 fitting both images. Each offset adds to the right strip without clipping. For width k compare the last k columns of left to the first k of right. Absolute residual sum is minimized between the two middle sorted differences because moving toward the median reduces at least as many errors as it increases. Return all widths tying for minimum mean absolute residual and the inclusive optimal integer offsets at each. A one-pixel match may be ambiguous. Use known geometric limits. No image modification is performed.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[7, 4, 3]], "right": [[2, 1, 9]], "minimum": 2, "maximum": 3}
```

Expected output

```json
{"matches": [[2, 2, 2]], "error": "0"}
```
