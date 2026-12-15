# PixelLocate v0.1.0

**DS-CAP-01-02: Native text and image input.**

PixelLocate takes saved boxes on a comparison sheet and recovers the corresponding pixels in the original images. Use it when a visual review or local model reports a rectangle on a resized panel, but you need the crop at source resolution. A box that touches padding or spans two images is rejected rather than assigned to the nearest panel. No model runs and no files leave the machine.

## Run the example

Python 3.10+ with Pillow 13.0.0:

    python -m pip install --only-binary=:all: -r requirements.txt
    python pixellocate.py sheet.png layout.json answers.json crops wide.png tall.png
    python oracle.py crops

The fixture comes from two intentionally designed raster inputs assembled using [the exact published PanelMap implementation](https://github.com/mitty93-lang/DeepThan0sSnap/tree/f3989f71d5f9b15ecffbf9768b29ba6408da6151/releases/panelmap/v0.1.0). Two human-authored example rectangles exercise a resized panel and an unscaled panel. The resulting 147×75 and 30×56 crops preserve the upright source pixels. Each receipt carries SHA-256 for the generated PNG plus the original sheet and layout bindings.

## Use your own data

Supply the PNG contact sheet, its unchanged PanelMap JSON and original images in panel order. In the answers JSON, use the example schema, the exact sheet and layout SHA-256, and an array of named rectangles. Coordinates range from 0 to 1,000,000 across each whole sheet axis: left, top, exclusive right and exclusive bottom. If a tool reports fractions or percentages, first convert using its documented convention. PixelLocate rounds outward at the original pixel boundary and never clips padding or multiple-image guesses. Crops use the source raster after EXIF orientation, not the sheet's resampled or alpha-flattened pixels. The tool supports up to four still images and up to 64 boxes within dimension and byte limits. It refuses an existing output directory or invalid evidence. The receipt is written last; check it before trusting an interrupted export.

- [Pillow image crop coordinates](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.crop)
- [DeepSeek-VL2 capability reference](https://github.com/deepseek-ai/DeepSeek-VL2)

Framework and direction: **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Original source MIT.
