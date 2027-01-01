# GraySeamPath v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Stitch two aligned grayscale tiles along a minimum absolute difference seam.

Supply left and right rectangular grayscale matrices of equal height (1 to 1024) and width up to 2048 each. Samples must be integers from 0 to 255. Set overlap to a positive integer no larger than either width. The last overlap columns of left align with the first columns of right. At each row add the absolute pixel difference to the cheapest preceding path within one column. The result minimizes summed difference along the seam. Ties prefer the smaller terminal column then smaller predecessors. Seam offsets start at zero within overlap. The right image supplies the seam and all pixels after it. No registration or brightness adjustment.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"left": [[9, 3, 1], [8, 0, 2]], "right": [[3, 4, 5], [4, 2, 6]], "overlap": 2}
```

Expected output

```json
{"cost": 0, "seam": [0, 1], "pixels": [[9, 3, 4, 5], [8, 0, 2, 6]]}
```
