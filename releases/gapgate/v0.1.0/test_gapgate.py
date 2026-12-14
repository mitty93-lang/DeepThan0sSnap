import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from gapgate import inspect
def clone(p):
    for f in ("manifest.json","example.json","example-result.json","example-text.json","example-text-result.json"):(p/f).write_bytes(Path(f).read_bytes())
class Checks(unittest.TestCase):
    def test_existing_receipts(self):
        o,m=inspect(Path("manifest.json"))
        self.assertEqual(o["accepted_count"],2)
        self.assertIn(b"Paris",m["text"])
        self.assertEqual(hashlib.sha256(m["text"]).hexdigest(),o["cases"][1]["candidate_sha256"])
    def test_static_syntax(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"example-result.json";r=json.loads(f.read_bytes());a=json.loads((p/"example.json").read_bytes())
            r["middle"]=")(";r["candidate_sha256"]=hashlib.sha256((a["prefix"]+r["middle"]+a["suffix"]).encode()).hexdigest();f.write_text(json.dumps(r))
            self.assertIn("invalid_python_syntax",inspect(p/"manifest.json")[0]["cases"][0]["issues"])
    def test_model_and_context(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"example-result.json";x=json.loads(f.read_bytes());x["model_sha256"]="0"*64;x["suffix_sha256"]="0"*64;f.write_text(json.dumps(x))
            self.assertEqual(set(inspect(p/"manifest.json")[0]["cases"][0]["issues"]),{"model_pin_mismatch","original_context_digest_mismatch"})
    def test_export_lock_and_drift(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);m=p/"manifest.json";a=p/"approved.json";o,b=inspect(m);a.write_text(json.dumps(o))
            args=[sys.executable,"gapgate.py",str(m),"--approved-receipt",str(a),"--emit-id","text"]
            self.assertEqual(subprocess.run(args,check=True,capture_output=True).stdout,b["text"])
            f=p/"example-text-result.json";f.write_bytes(f.read_bytes()+b" ")
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
    def test_path_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);m=p/"manifest.json";x=json.loads(m.read_bytes());x["cases"][0]["request"]="../example.json";m.write_text(json.dumps(x))
            with self.assertRaises(ValueError):inspect(m)
    def test_cli_report_does_not_expose_text(self):
        r=subprocess.run([sys.executable,"gapgate.py","manifest.json"],check=True,capture_output=True,text=True)
        self.assertNotIn("Paris",r.stdout);self.assertEqual(json.loads(r.stdout)["accepted_count"],2)
