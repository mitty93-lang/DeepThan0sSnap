import io
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from imagenear import measure,regular,search

def sample(color,mode="RGB"):
    b=io.BytesIO()
    with Image.new(mode,(8,8),color) as im: im.save(b,format="PNG")
    return b.getvalue()

class Images(unittest.TestCase):
    def test_uniform_hash(self):
        self.assertEqual(measure(sample("white"))[2],0)
    def test_transparent_is_white(self):
        self.assertEqual(measure(sample((0,0,0,0),"RGBA"))[2],0)
    def test_bad_file(self):
        with self.assertRaises(OSError): measure(b"not an image")
    def test_traversal_rejected(self):
        with self.assertRaises(ValueError): regular(Path("."),"../other.png")
    def test_not_a_png_name(self):
        with self.assertRaises(ValueError): regular(Path("."),"a.jpg")
    def test_exact_match(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td); b=sample("white")
            for name in ("q.png","a.png"): (p/name).write_bytes(b)
            r=search(p,dict(query="q.png",archive=["a.png"],max_distance=0))
            self.assertEqual(r["matches"][0]["status"],"byte_exact")
    def test_bad_threshold(self):
        with self.assertRaises(ValueError): search(Path("."),dict(archive=["a.png"],max_distance=True))
