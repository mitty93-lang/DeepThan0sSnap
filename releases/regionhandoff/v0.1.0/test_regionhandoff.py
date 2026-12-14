import json
from pathlib import Path
import subprocess
import sys
import unittest
from regionhandoff import check,digest
P=Path(__file__).parent
def b(n):return (P/n).read_bytes()
def jb(x):return json.dumps(x).encode()
class Handoff(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(b("plan.json"));self.r={n:b(n+".json") for n in ("primary","fallback")}
    def run_check(self):return check(jb(self.p),self.r)
    def alter(self,key,func):
        r=json.loads(self.r[key]);func(r);self.r[key]=jb(r);self.p["route_pins"][key]=digest(self.r[key])
    def test_inclusive_expiry_and_transition(self):
        r=self.run_check()
        self.assertTrue(r["phases"][0]["passed"]);self.assertFalse(r["ready"])
        self.assertEqual(r["phases"][1]["approved_alternatives"],0)
        self.assertEqual(r["phases"][1]["routes"]["fallback"]["endpoint_day_checks"][0]["reason_codes"],["terms_not_in_effect"])
        self.assertNotIn(b"https://",jb(r))
    def test_expiry_after_first_day_still_holds(self):
        self.p["phases"]=[dict(id="expanded",**{"from":"2026-12-14","through":"2026-12-18"},primary="primary",alternatives=["fallback"],min_alternatives=1)]
        r=self.run_check()["phases"][0]
        self.assertFalse(r["passed"])
        self.assertFalse(r["routes"]["fallback"]["endpoint_day_checks"][0]["reason_codes"])
    def test_digest_hold(self):
        self.r["primary"]+=b" "
        with self.assertRaisesRegex(ValueError,"digest mismatch"):self.run_check()
    def test_gap_fails(self):
        self.p["phases"][1]["from"]="2026-12-18"
        with self.assertRaisesRegex(ValueError,"contiguously"):self.run_check()
    def test_duplicate_same_route_identity_fails(self):
        other=json.loads(self.r["primary"])["deployment"]
        self.alter("fallback",lambda r:r.update(deployment=other))
        with self.assertRaisesRegex(ValueError,"route aliases"):self.run_check()
    def test_approved_renewal(self):
        def extend(r):
            terms=json.loads(r["terms_json"]);terms["expires_on"]="2026-12-22";x=jb(terms)
            r["terms_json"]=x.decode();r["policy"]["approved_terms_sha256"]=digest(x)
        self.alter("fallback",extend)
        self.assertTrue(self.run_check()["ready"])
    def test_actual_cli(self):
        r=subprocess.run([sys.executable,"-B","regionhandoff.py","plan.json","--route","primary=primary.json","--route","fallback=fallback.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,1,r.stderr);self.assertFalse(json.loads(r.stdout)["ready"])
