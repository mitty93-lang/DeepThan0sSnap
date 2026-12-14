import json
from pathlib import Path
import subprocess
import sys
import unittest
from contextpack import pack
class Pack(unittest.TestCase):
    def test_exact_roundtrip(self):
        orig=Path("document.txt").read_bytes()
        r=pack(orig,80)
        self.assertEqual(b"".join(c["text"].encode() for c in r["chunks"]),orig)
        self.assertEqual(len(r["chunks"]),3)
    def test_newlines_retained(self):
        orig=(b"ABCDEFGHIJK\r\n\r\n"+b"zzz\n")
        r=pack(orig,16)
        self.assertEqual([c["text"] for c in r["chunks"]],["ABCDEFGHIJK\r\n\r\n","zzz\n"])
    def test_square_fits_combines(self):
        self.assertEqual(len(pack(b"a\n\nb\n",16)["chunks"]),1)
    def test_oversize(self):
        with self.assertRaisesRegex(ValueError,"whole block 1"): pack(b"a"*17,16)
    def test_bad_utf8(self):
        with self.assertRaises(UnicodeError): pack(b"\xff",16)
    def test_empty(self):
        with self.assertRaises(ValueError): pack(b" \n\n",16)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","contextpack.py","document.txt","--chunk-bytes","80"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(0,Path("EXPECTED.json").read_bytes()))
