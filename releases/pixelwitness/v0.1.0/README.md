# PixelWitness v0.1.0

Check exact RGBA evidence in a saved PNG. Declare expected colors and counts inside pixel boxes, then get observed counts, the first matching coordinate for each color, and an exit status suitable for local visual regression checks. It never fetches the image or calls an AI model.

```sh
python -m pip install -r requirements.txt
python pixelwitness.py swatches.png expectations.json
```

Python 3.11+ and Pillow 13.0.0. Boxes use upright PNG coordinates and half-open bounds after EXIF transpose. Colors are exact decoded `#RRGGBBAA`; transparent pixels retain their RGB values, and partial alpha is not composited. The tool does not apply a monitor/color profile or infer visual similarity. Unlisted colors are counted but only declared colors gate success. Exit 0 means exact counts; 1 reports valid mismatches; 2 means invalid data and emits no report. The original calibration fixture comes from an independent standard-library PNG encoder and contains five red, four partially transparent green, and three transparent pixels.

Verify with `python -m unittest -v` and rebuild with `python package.py ../PixelWitness.zip`.

Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
