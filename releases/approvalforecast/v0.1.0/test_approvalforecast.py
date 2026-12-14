import json
from pathlib import Path
import subprocess
import sys
import unittest
from approvalforecast import review,digest
P=Path(__file__).parent
def b(n):return(P/n).read_bytes()
def js(x):return json.dumps(x).encode()
class Tests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(b("policy.json"));self.plan=b("example-plan.json");self.state=b("example-state.json")
    def do(self):return review(js(self.p),self.plan,self.state)
    def test_original_state_and_review_window(self):
        r=self.do();self.assertEqual(r["review_rows"],3)
        self.assertEqual(r["occurrences"][0]["status"],"completed")
        x=r["occurrences"][1]
        self.assertEqual(x["window"],["2026-12-13T13:20:00Z","2026-12-13T14:05:00Z"])
        self.assertEqual(x["reasons"],["approval_expires_before_finish"])
    def test_finish_equals_expiry_is_covered(self):
        self.p["duration_minutes"]["review"]=40
        self.assertEqual(self.do()["occurrences"][1]["status"],"covered_by_saved_approval")
    def test_pending_dependency_distinct(self):
        self.assertIn("dependencies_not_completed_as_of",self.do()["occurrences"][3]["reasons"])
    def test_exact_pins(self):
        self.state+=b" "
        with self.assertRaisesRegex(ValueError,"reviewed digest"):self.do()
    def test_stale_approval(self):
        x=json.loads(self.state);x["approvals"][1]["fingerprint"]="0"*64;self.state=js(x);self.p["state_sha256"]=digest(self.state)
        self.assertEqual(self.do()["occurrences"][1]["reasons"],["approval_fingerprint_changed"])
    def test_observation_horizon_and_scope(self):
        self.p["horizon"]="2026-12-13T13:25:00Z";self.assertEqual(self.do()["future_rows_outside_horizon"],2)
        del self.p["duration_minutes"]["review"]
        with self.assertRaisesRegex(ValueError,"one duration"):self.do()
    def test_actual_cli(self):
        x=subprocess.run([sys.executable,"-B","approvalforecast.py","policy.json","example-plan.json","example-state.json"],cwd=P,capture_output=True)
        self.assertEqual(x.returncode,1,x.stderr);self.assertEqual(json.loads(x.stdout)["review_rows"],3)
