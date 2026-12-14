from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from redactwitness import verify

O=Path("original.txt").read_bytes()
C=Path("candidate.txt").read_bytes()
R=json.loads(Path("review.json").read_text())

class Evidence(unittest.TestCase):
    def test_independent_manual_candidate(self):
        candidate=O.replace(b"SAMPLE-42",b"[IDENTIFIER REDACTED]").replace(b"example@example.invalid",b"[CONTACT REDACTED]")
        self.assertEqual(candidate,C)
        self.assertEqual(verify(O,C,R)["spans_reviewed"],2)
        self.assertEqual(verify(O,C,R)["status"],"pass")
    def test_no_leaks_or_unapproved_extra_change(self):
        result=verify(O,C.replace(b"internal",b"external"),R)
        self.assertEqual(result["status"],"hold")
        self.assertNotIn("external",json.dumps(result))
        self.assertNotIn("example",json.dumps(verify(O,O,R)))
    def test_missing_approved_replacement(self):
        self.assertEqual(verify(O,C.replace(b"[CONTACT REDACTED]",b"example@example.invalid"),R)["status"],"hold")
    def test_source_drift_invalid(self):
        with self.assertRaises(ValueError): verify(O+b" ",C,R)
    def test_reject_overlap_and_bad_marker(self):
        d=deepcopy(R)
        d["spans"].append(dict(d["spans"][0],id="extra"))
        with self.assertRaises(ValueError): verify(O,C,d)
        d=deepcopy(R)
        d["spans"][0]["marker"]="preserve"
        with self.assertRaises(ValueError): verify(O,C,d)
    def test_reject_bad_utf8(self):
        with self.assertRaises(UnicodeError): verify(O,b"\xff",R)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","redactwitness.py","review.json","original.txt","candidate.txt"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(0,Path("EXPECTED.json").read_bytes()))
