from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest
from routereceipt import compare,unique

RAW=Path("routeproof-plan.json").read_bytes()
PLAN=json.loads(RAW)
EX=json.loads(Path("example.json").read_text())
class Receipt(unittest.TestCase):
    def test_independent_count_map(self):
        self.assertEqual(compare(PLAN,EX)["counts"],dict(preferred=1,permitted_alternative=1,hold=2,no_success=1))
    def test_missing_differs_from_disallowed(self):
        x=compare(PLAN,EX)["findings"]
        self.assertEqual(x["c"]["findings"],["provider_outside_declared_list"])
        self.assertEqual(x["d"]["findings"],["served_identity_missing"])
    def test_exact_model_only(self):
        r=dict(EX["receipts"][0],served_model="example/review-demo-v2")
        self.assertEqual(compare(PLAN,{"receipts":[r]})["findings"]["a"]["findings"],["served_model_mismatch"])
    def test_failed_claiming_service(self):
        r=dict(EX["receipts"][0],status="failed")
        self.assertEqual(compare(PLAN,{"receipts":[r]})["findings"]["a"]["findings"],["failed_row_has_served_identity"])
    def test_duplicate_id_and_key(self):
        with self.assertRaises(ValueError): compare(PLAN,{"receipts":EX["receipts"]*2})
        with self.assertRaises(ValueError): json.loads('{"a":0,"a":1}',object_pairs_hook=unique)
    def test_wrong_pin(self):
        c=subprocess.run([sys.executable,"-B","routereceipt.py","routeproof-plan.json","example.json","--plan-sha256","0"*64],capture_output=True)
        self.assertEqual(c.returncode,2)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","routereceipt.py","routeproof-plan.json","example.json","--plan-sha256",sha256(RAW).hexdigest()],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(1,Path("EXPECTED.json").read_bytes()))
