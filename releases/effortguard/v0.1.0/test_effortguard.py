import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path
from effortguard import verify

RAW=Path("policy.json").read_bytes()
POL=json.loads(RAW)
REQ=json.loads(Path("example.json").read_text())
DIGEST=hashlib.sha256(RAW).hexdigest()

class Rules(unittest.TestCase):
    def test_inclusive_headroom(self):
        row=verify(POL,REQ)["requests"][0]
        self.assertEqual((row["status"],row["allocated_final_headroom"]),("pass",24))
    def test_short_headroom(self):
        self.assertEqual(verify(POL,REQ)["requests"][1]["issues"],["insufficient_final_headroom"])
    def test_no_revision_fallback(self):
        self.assertEqual(verify(POL,REQ)["requests"][3]["issues"],["undeclared_exact_profile"])
    def test_distinct_issues_and_counts(self):
        r=verify(POL,REQ)
        self.assertEqual((r["held"],r["requests"][2]["issues"]),(3,["thinking_outside_declared_range","output_above_declared_cap"]))
    def test_invalid_policy_and_boolean(self):
        with self.assertRaises(ValueError):
            verify({"profiles":[dict(POL["profiles"][0],max_output=47)]},REQ)
        with self.assertRaises(ValueError):
            verify(POL,{"requests":[dict(REQ["requests"][0],think=True)]})
    def test_digest_mismatch_rejected(self):
        c=subprocess.run([sys.executable,"-B","effortguard.py","policy.json","example.json","--policy-sha256","0"*64],capture_output=True)
        self.assertEqual(c.returncode,2)
        self.assertIn(b"SHA-256 does not match",c.stderr)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","effortguard.py","policy.json","example.json","--policy-sha256",DIGEST],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(1,Path("EXPECTED.json").read_bytes()))
