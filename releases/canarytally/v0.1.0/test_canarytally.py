from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest
from canarytally import audit

FIX=json.loads(Path("example.json").read_text())

class Gates(unittest.TestCase):
    def test_independent_rate_and_inclusive_limits(self):
        row=audit(FIX)["windows"]["first"]
        self.assertEqual((row["observed_basis_points"],row["error_basis_points"],row["findings"]),("1000","200",[]))
    def test_error_and_p95_hold(self):
        row=audit(FIX)["windows"]["second"]
        self.assertEqual(Fraction(row["error_basis_points"]),Fraction(1000,3))
        self.assertEqual(row["findings"],["error_rate_exceeded","p95_exceeded"])
    def test_missing_is_not_zero(self):
        self.assertEqual(audit(FIX)["windows"]["third"]["findings"],["missing_observation"])
    def test_unplanned_window(self):
        d=deepcopy(FIX)
        d["observed"]["windows"].append(dict(d["observed"]["windows"][0],id="unplanned"))
        self.assertEqual(audit(d)["windows"]["unplanned"]["findings"],["unplanned_observation"])
    def test_exact_revision(self):
        d=deepcopy(FIX)
        d["observed"]["version"]="r2"
        with self.assertRaises(ValueError): audit(d)
    def test_zero_and_bad_count(self):
        d=deepcopy(FIX)
        d["observed"]["windows"][0].update(total=0,canary=0,errors=0,p95_ms=None)
        self.assertIn("missing_exposure",audit(d)["windows"]["first"]["findings"])
        d["observed"]["windows"][0]["errors"]=1
        with self.assertRaises(ValueError): audit(d)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","canarytally.py","example.json"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(1,Path("EXPECTED.json").read_bytes()))
