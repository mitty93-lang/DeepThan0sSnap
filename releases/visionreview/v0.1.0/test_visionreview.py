import json
from pathlib import Path
import subprocess
import sys
import unittest
from visionreview import review,h
P=Path(__file__).parent
def raw(n):return (P/n).read_bytes()
def rows(b):return [json.loads(x) for x in b.splitlines()]
class Case(unittest.TestCase):
    def setUp(self):
        self.a=raw("baseline.jsonl");self.b=raw("candidate-example.jsonl");self.p=json.loads(raw("policy.json"))
    def do(self):return review(json.dumps(self.p).encode(),self.a,self.b)
    def change(self,rows):
        self.b="".join(json.dumps(x)+"\n" for x in rows).encode();self.p["candidate_sha256"]=h(self.b)
    def test_known_baseline_and_retained_variants(self):
        r=self.do();self.assertEqual(r["match_counts"],dict(baseline=3,candidate=1));self.assertEqual(r["regressions"],2)
        self.assertEqual([x["candidate"] for x in r["cases"]],["different","truncated","match"])
        self.assertNotIn("Illustrative replacement answer",json.dumps(r))
    def test_valid_candidate_agreement(self):
        self.b=self.a;self.p["candidate_sha256"]=h(self.b);self.assertTrue(self.do()["ready"])
    def test_missing_not_denominator_drop(self):
        self.change(rows(self.b)[1:])
        self.assertEqual(next(x for x in self.do()["cases"] if x["id"]=="red")["candidate"],"missing")
    def test_missing_digest_or_bad_image_rejected(self):
        self.b+=b" "
        with self.assertRaisesRegex(ValueError,"digest mismatch"):self.do()
        x=rows(self.b.strip());x[0]["image_sha256"]="0"*64;self.change(x)
        with self.assertRaisesRegex(ValueError,"image identity"):self.do()
    def test_duplicate_or_extra_rows_refused(self):
        x=rows(self.b);self.change(x+[x[0]])
        with self.assertRaisesRegex(ValueError,"duplicate or undeclared"):self.do()
    def test_exact_not_substring(self):
        x=rows(self.b);x[1]["answer"]="not blue";self.change(x)
        self.assertEqual(self.do()["cases"][0]["candidate"],"different")
    def test_actual_cli(self):
        q=subprocess.run([sys.executable,"-B","visionreview.py","policy.json","baseline.jsonl","candidate-example.jsonl"],cwd=P,capture_output=True)
        self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(json.loads(q.stdout)["regressions"],2)
