import json
from pathlib import Path
import subprocess
import sys
import unittest
from registryguard import verify,sha
P=Path(__file__).parent
def b(n): return (P/n).read_bytes()
def d(x): return json.dumps(x).encode()
class Guard(unittest.TestCase):
    def setUp(self):
        self.baseline=b("modelledger-example.json");self.candidate=b("candidate.json");self.work=b("example-jobs.json");self.policy=json.loads(b("policy.json"))
    def run_guard(self): return verify(self.baseline,self.candidate,self.work,d(self.policy))
    def repin_candidate(self,v):
        self.candidate=d(v);self.policy["candidate_sha256"]=sha(self.candidate)
    def test_complete_demo(self):
        r=self.run_guard();self.assertFalse(r["ready"])
        a=next(x for x in r["workloads"] if "pocketsphinx-en-us" in x["baseline"])
        self.assertEqual(a["lost"],[{"model":"pocketsphinx-en-us","reasons":["missing_protocol"]}])
        self.assertEqual(a["flags"],["minimum_unmet","retained_models_missing"])
        v=next(x for x in r["workloads"] if "cmu-flite-slt" in x["baseline"])
        self.assertEqual(v["gained"],["demo-voice-backup"]);self.assertFalse(v["flags"])
        self.assertFalse(v["baseline_meets_minimum"])
    def test_restoring_protocol_passes(self):
        v=json.loads(self.candidate);v["models"][0]["protocols"]={"local":["generate"]}
        self.repin_candidate(v);self.assertTrue(self.run_guard()["ready"])
    def test_wrong_snapshot_pin(self):
        self.candidate+=b" "
        with self.assertRaisesRegex(ValueError,"unmatched input digest"): self.run_guard()
    def test_removed_model_not_protocol_change(self):
        c=json.loads(self.candidate); c["models"]=c["models"][1:]
        self.repin_candidate(c)
        a=next(x for x in self.run_guard()["workloads"] if "pocketsphinx-en-us" in x["baseline"])
        self.assertEqual(a["lost"][0]["reasons"],["model_removed"])
    def test_incomplete_policies_fail(self):
        self.policy["requirements"].pop(next(iter(self.policy["requirements"])))
        with self.assertRaisesRegex(ValueError,"every workload"): self.run_guard()
    def test_impossible_retained_baseline_fails(self):
        self.policy["requirements"][next(iter(self.policy["requirements"]))]["retain"]=["absent"]
        with self.assertRaisesRegex(ValueError,"already support"): self.run_guard()
    def test_actual_cli(self):
        argv=[sys.executable,"-B","registryguard.py","modelledger-example.json","candidate.json","example-jobs.json","policy.json"]
        r=subprocess.run(argv,cwd=P,capture_output=True)
        self.assertEqual(r.returncode,1,r.stderr);self.assertFalse(json.loads(r.stdout)["ready"])
