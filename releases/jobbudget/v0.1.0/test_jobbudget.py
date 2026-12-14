import json
from pathlib import Path
import subprocess
import sys
import unittest
from jobbudget import review,digest
P=Path(__file__).parent
class Checks(unittest.TestCase):
    def setUp(self):
        self.b=(P/"capture.json").read_bytes();self.p=json.loads((P/"plan.json").read_bytes())
    def do(self):return review(self.b,json.dumps(self.p).encode())
    def test_exact_hand_timing(self):
        r=self.do();x=next(j for j in r["jobs"] if j["stage"]=="COMPLETED")
        self.assertEqual((x["queue"]["microseconds"],x["run"]["microseconds"]),(2000000,8000000))
        self.assertFalse(x["review_needed"])
    def test_current_times_and_missing_start(self):
        r=self.do();self.assertEqual(r["review_jobs"],2)
        v={j["run"]["state"] for j in r["jobs"] if j["stage"]=="RUNNING"}
        self.assertEqual(v,{"over_limit","insufficient_evidence"})
        q=next(j for j in r["jobs"] if j["stage"]=="SCHEDULING")
        self.assertEqual(q["queue"]["microseconds"],2000000);self.assertEqual(q["run"]["state"],"not_applicable")
    def test_future_event_abort(self):
        self.p["as_of"]="2026-12-14T10:39:30Z"
        with self.assertRaisesRegex(ValueError,"after the approved"):self.do()
    def test_changed_capture_rejected(self):
        self.b+=b" "
        with self.assertRaisesRegex(ValueError,"digest does not match"):self.do()
    def test_undergoing_wait_fails_on_earlier_policy(self):
        self.p["max_queue_ms"]=1999
        x=next(j for j in self.do()["jobs"] if j["stage"]=="SCHEDULING")
        self.assertEqual(x["queue"]["state"],"over_limit")
    def test_secret_fields_not_in_report(self):
        raw=json.dumps(self.do())
        for word in ("sample-active","DO_NOT_PRINT","not for output","command"):self.assertNotIn(word,raw)
    def test_empty_export_rejected(self):
        self.b=b"[]"; self.p["capture_sha256"]=digest(self.b)
        with self.assertRaisesRegex(ValueError,"empty export"):self.do()
    def test_actual_cli(self):
        x=subprocess.run([sys.executable,"-B","jobbudget.py","capture.json","plan.json"],cwd=P,capture_output=True)
        self.assertEqual(x.returncode,1,x.stderr);self.assertEqual(json.loads(x.stdout)["review_jobs"],2)
