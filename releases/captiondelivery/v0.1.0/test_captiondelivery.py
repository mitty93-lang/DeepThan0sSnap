import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from captiondelivery import audit,sha
from example_setup import assets
P=Path(__file__).parent
class Checks(unittest.TestCase):
    def test_analytic_timing_density_and_redaction(self):
        r=audit(*assets());self.assertFalse(r["ready"]);self.assertEqual(r["wav_frames"],16000)
        self.assertEqual(r["cues"][0]["characters"],5)
        self.assertEqual(r["cues"][1]["flags"],["past_audio_end","reading_rate","line_length"])
        self.assertNotIn("reading rate is long",json.dumps(r))
    def test_exact_audio_end(self):
        r=audit(*assets(b"WEBVTT\n\n00:01.500 --> 00:02.000\nReady\n"));self.assertTrue(r["ready"])
    def test_overlaps_short_and_upstream(self):
        r=audit(*assets(b"WEBVTT\n\n00:00.000 --> 00:01.000\nHello\n\n00:00.900 --> 00:01.000\nHi\n",["review"]))
        self.assertEqual(r["cues"][1]["flags"],["overlap_or_out_of_order","too_short"])
        self.assertEqual(r["warnings"],["upstream_caption_warnings"])
    def test_pinned_receipt_and_pair(self):
        a,v,r,p=assets()
        with self.assertRaisesRegex(ValueError,"receipt SHA"):audit(a,v,r+b" ",p)
        with self.assertRaisesRegex(ValueError,"delivery bytes"):audit(a,v+b" ",r,p)
    def test_metadata_cannot_override_wave(self):
        a,v,r,p=assets();rd=json.loads(r);rd["frames"]+=1;r=json.dumps(rd).encode()
        pd=json.loads(p);pd["receipt_sha256"]=sha(r)
        with self.assertRaisesRegex(ValueError,"properties disagree"):audit(a,v,r,json.dumps(pd).encode())
    def test_unknown_format_rejected(self):
        with self.assertRaises(ValueError):audit(*assets(b"WEBVTT\n\n00:00.000 --> 00:01.000\n<b>Hi</b>\n"))
        self.assertEqual(audit(*assets(b"WEBVTT\n"))["warnings"],["empty_caption_track"])
    def test_actual_cli(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); names=["a.wav","a.vtt","r.json","p.json"]
            for n,b in zip(names,assets()):(p/n).write_bytes(b)
            c=subprocess.run([sys.executable,"-B",str(P/"captiondelivery.py"),*names],cwd=p,capture_output=True)
            self.assertEqual(c.returncode,1,c.stderr);self.assertFalse(json.loads(c.stdout)["ready"])
