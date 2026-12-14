import json
from pathlib import Path
import subprocess
import sys
import unittest
from tiergate import gate,digest
P=Path(__file__).parent
def b(n): return (P/n).read_bytes()
def js(x): return json.dumps(x).encode()
class GateTest(unittest.TestCase):
    def setUp(self):
        self.c={n:b(n+".json") for n in ("standard","burst")}
        self.p=json.loads(b("policy.json"))
    def run_gate(self):return gate(js(self.p),self.c)
    def test_actual_two_distinct_cohorts(self):
        r=self.run_gate();self.assertEqual(r["passes_all_cohorts"],["serverless"])
        burst,standard=r["cohorts"]
        self.assertEqual(burst["arms"]["dedicated"]["paired_p95_ms"],600)
        self.assertEqual(standard["arms"]["dedicated"]["failure_rate_bps_exact"],"10000/3")
        self.assertEqual(standard["arms"]["dedicated"]["flags"],["failure_rate_above_limit"])
    def test_exact_boundary(self):
        self.p["cohorts"][0]["max_fail_bps"]["dedicated"]=3334
        self.assertTrue(self.run_gate()["cohorts"][1]["arms"]["dedicated"]["passes"])
        self.p["cohorts"][0]["max_fail_bps"]["dedicated"]=3333
        self.assertFalse(self.run_gate()["cohorts"][1]["arms"]["dedicated"]["passes"])
    def test_minimum_successes(self):
        self.p["cohorts"][0]["min_pairs"]=3
        r=self.run_gate();self.assertEqual(r["passes_all_cohorts"],[])
        self.assertIn("insufficient_paired_successes",r["cohorts"][1]["arms"]["serverless"]["flags"])
    def test_bad_digest(self):
        self.c["burst"]+=b" "
        with self.assertRaisesRegex(ValueError,"digest mismatch"): self.run_gate()
    def test_unpaired_capture_rejected(self):
        changed=json.loads(self.c["burst"]);changed["dedicated"].pop()
        self.c["burst"]=js(changed);self.p["cohorts"][1]["sha256"]=digest(self.c["burst"])
        with self.assertRaisesRegex(ValueError,"case sets"): self.run_gate()
    def test_extra_and_missing_rejected(self):
        self.c["extra"]=b("burst.json")
        with self.assertRaisesRegex(ValueError,"exactly match"): self.run_gate()
        self.c.pop("burst")
        with self.assertRaisesRegex(ValueError,"missing"): self.run_gate()
    def test_real_cli(self):
        r=subprocess.run([sys.executable,"-B","tiergate.py","policy.json","--capture","standard=standard.json","--capture","burst=burst.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)["passes_all_cohorts"],["serverless"])
