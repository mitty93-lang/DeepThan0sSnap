from pathlib import Path
import subprocess
import sys
import unittest
from mailleaf import convert
EML=Path("example.eml").read_bytes()
class Mail(unittest.TestCase):
    def test_decoded_and_escaped(self):
        r=convert(EML)
        self.assertIn("Café archive notice",r)
        self.assertIn("The café opens &lt;draft&gt;",r)
    def test_privacy_inclusion(self):
        r=convert(EML)
        self.assertIn("Attachment parts omitted: 1",r)
        for token in ("ATTACHMENT_NOT_EXPORTED","ALTERNATIVE_NOT_EXPORTED","private.txt","desk@"):
            self.assertNotIn(token,r)
    def test_no_remote_tags(self):
        self.assertNotIn("<img",convert(EML))
    def test_missing_plain(self):
        with self.assertRaises(ValueError): convert(Path("invalid.eml").read_bytes())
    def test_ambiguous(self):
        msg=b"Subject: example\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=Z\n\n--Z\nContent-Type: text/plain\n\nOne\n--Z\nContent-Type: text/plain\n\nTwo\n--Z--\n"
        with self.assertRaises(ValueError): convert(msg)
    def test_no_subject(self):
        with self.assertRaises(ValueError): convert(b"Content-Type: text/plain\n\nOnly text")
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","mailleaf.py","example.eml"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(0,Path("EXPECTED.html").read_bytes()))
