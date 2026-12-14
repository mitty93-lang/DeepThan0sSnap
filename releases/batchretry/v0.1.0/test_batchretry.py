import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from batchretry import inspect
def clone(p):
    for n in ("policy.json","input.jsonl","predictions.jsonl","failures.jsonl"):(p/n).write_bytes(Path(n).read_bytes())
class Checks(unittest.TestCase):
    def test_subset_and_receipt(self):
        p,l=inspect(Path("policy.json"));self.assertEqual(([x["source_line"] for x in p["entries"]],p["review_required"]),([2,3],[]))
        self.assertNotIn("sample B",json.dumps(p));self.assertIn(b"sample B",l[1])
    def test_cap(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"policy.json";a=json.loads(f.read_bytes());a["max_retry"]=1;f.write_text(json.dumps(a))
            self.assertIn("retry_cap_exceeded",inspect(f)[0]["review_required"])
    def test_foreign_and_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"predictions.jsonl";f.write_bytes(f.read_bytes()+b'{"key":"first","prediction":{}}\n{"key":"outsider","prediction":{}}\n')
            self.assertEqual(set(inspect(p/"policy.json")[0]["review_required"]),{"foreign_output_keys","duplicate_or_conflicting_output"})
    def test_unlisted_failure_not_eligible(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"policy.json";a=json.loads(f.read_bytes());a["retry_codes"]=[];f.write_text(json.dumps(a))
            self.assertEqual([x["source_line"] for x in inspect(f)[0]["entries"]],[3])
    def test_approval_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);m=p/"policy.json";v=p/"approved.json";v.write_text(json.dumps(inspect(m)[0]))
            args=[sys.executable,"batchretry.py",str(m),"--approved-plan",str(v)]
            observed=subprocess.run(args,check=True,capture_output=True).stdout
            self.assertEqual(observed,b"\n".join((p/"input.jsonl").read_bytes().splitlines()[1:3])+b"\n")
            f=p/"input.jsonl";f.write_bytes(f.read_bytes().replace(b"sample B",b"changed B"))
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
    def test_cli_default(self):
        p=subprocess.run([sys.executable,"batchretry.py","policy.json"],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(p.stdout)["eligible_count"],2)
