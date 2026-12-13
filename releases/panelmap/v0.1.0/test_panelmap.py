import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from PIL import Image
from fixture import make
from panelmap import sheet,load

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)/"inputs"
        make(self.root)
        self.a=self.root/"wide.png";self.b=self.root/"tall.png"
    def test_independent_coordinates_and_color(self):
        raw,x=sheet([self.a,self.b],128)
        self.assertEqual(x["size"],[292,184])
        self.assertEqual([p["content_rect"] for p in x["panels"]],[[70,105,82,111],[213,102,219,114]])
        with Image.open(BytesIO(raw)) as im:
            self.assertEqual(im.getpixel((70,105)),(221,5,37))
            self.assertEqual(im.getpixel((213,102)),(4,173,20))
            self.assertEqual(im.getpixel((23,17)),(15,39,65))
        self.assertEqual(x["output_sha256"],hashlib.sha256(raw).hexdigest())
    def test_independent_magick_decoder(self):
        tool=shutil.which("magick")
        if not tool: self.skipTest("optional ImageMagick decoder absent")
        b,_=sheet([self.a,self.b],128)
        out=self.root/"sheet.png"
        out.write_bytes(b)
        details=subprocess.check_output([tool,str(out),"-format","%w %h %[pixel:p{70,105}] %[pixel:p{213,102}]","info:"]).decode()
        self.assertEqual(details,"292 184 srgb(221,5,37) srgb(4,173,20)")
    def test_orientation_and_metadata_stripping(self):
        p=self.root/"rotated.jpg"
        im=Image.new("RGB",(8,16),"blue")
        exif=im.getexif(); exif[274]=6;exif[270]="original metadata marker"
        im.save(p,exif=exif)
        r,m=sheet([p],128)
        self.assertEqual(m["panels"][0]["oriented_size"],[16,8])
        self.assertEqual(m["panels"][0]["orientation_applied"],6)
        self.assertNotIn(b"original metadata marker",r)
    def test_transparency_and_no_upscale(self):
        b,r=sheet([self.root/"transparent.png"],128)
        x,y,x1,y1=r["panels"][0]["content_rect"]
        self.assertEqual((x1-x,y1-y),(4,4))
        self.assertEqual(Image.open(BytesIO(b)).getpixel((x,y)),(255,255,255))
    def test_invalid_or_oversize(self):
        p=self.root/"bad.png";p.write_bytes(b"text")
        with self.assertRaises(OSError): load(p)
        Image.new("RGB",(4100,1)).save(p)
        with self.assertRaises(ValueError): load(p)
        with self.assertRaises(ValueError): sheet([self.a]*5,128)
    def test_actually_write_and_guard_existing(self):
        out=self.root/"out.png"
        args=[sys.executable,str(D/"panelmap.py"),str(out),str(self.a),str(self.b),"--cell","128"]
        x=subprocess.check_output(args)
        self.assertEqual(json.loads(x),json.loads((D/"EXPECTED.json").read_text()))
        digest=hashlib.sha256(out.read_bytes()).hexdigest()
        r=subprocess.run(args,capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(hashlib.sha256(out.read_bytes()).hexdigest(),digest)

if __name__=="__main__":
    unittest.main()
