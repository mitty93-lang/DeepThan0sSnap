# PanelMap v0.1.0

PanelMap places up to four local images into one clearly labeled comparison sheet. Use the output as a single visual attachment for a model or teammate and refer to panels by letter: for example, “Compare the labels in A and B.” It outputs precise panel and occupied-image rectangles so the same layout can be checked without guessing where an image begins.

```sh
python3 -m pip install -r requirements.txt
python3 fixture.py demo-inputs
python3 panelmap.py comparison.png demo-inputs/wide.png demo-inputs/tall.png --cell 128 > layout.json
```

The example outputs a 292×184 PNG with panels A and B. Use 1–4 still PNG/JPEG inputs. The layout takes images in argument order, honors JPEG/PNG orientation metadata, preserves aspect ratio, never upscales, centers smaller images and flattens transparency on white. The PNG is newly generated; it does not carry source EXIF or other image metadata. Visible information in the image still remains. The JSON records each input's byte digest, size and oriented size, plus output coordinates with exclusive right/bottom edges. Limits: 8 MiB per input, at most 4,096 pixels per side and 8 million total pixels per input. Output files must not already exist.

This release advances DS-CAP-01-02, Native text and image input, by preparing comparison input on a local machine. It does not produce a model response, assess visual accuracy or contact a service; [ChromaLens](https://github.com/mitty93-lang/DeepThan0sSnap/tree/main/releases/chromalens/v0.1.0) is the separately qualified local visual inference release. See [Pillow ImageOps](https://pillow.readthedocs.io/en/stable/reference/ImageOps.html) for orientation handling. No upstream art is bundled.

Verify using `sha256sum -c SHA256SUMS` and `python3 -B -m unittest -v`; rebuild using `python3 package.py ../rebuilt.zip`. The optional ImageMagick case independently decodes the output and reads panel pixels. The example output is deterministic with the same runtime, Pillow and compression-library versions.

Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT.
