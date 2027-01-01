# GrayStripFit v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Rank candidate horizontal grayscale overlaps and retain every tied minimum.

Supply left and right rectangular grayscale arrays with equal height (1 through 256), widths up to 2048 and integer samples from 0 to 255. The inclusive minimum and maximum widths must be positive and at most 512 and fit both images. Each width k aligns the last k columns of left with the first k columns of right. Compare total absolute differences divided by the number of compared samples using exact fractions. The error is returned as a string. A unique minimum does not guarantee a correct registration. Repeating patterns can yield several equally valid widths. Vertical alignment is assumed.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[7, 4, 3]], "right": [[4, 3, 9]], "minimum": 1, "maximum": 3}
```

Expected output

```json
{"widths": [2], "mean_absolute_error": "0", "unique": true}
```
