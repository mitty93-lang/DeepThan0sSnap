import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from threadseal import preview,authorize,h
P=Path(__file__).parent
def b(n):return(P/n).read_bytes()
def js(x):return json.dumps(x).encode()
class Tests(unittest.TestCase):
    def setUp(self):self.raw=b("sample.json"); self.plan=b("plan.json"); self.ap=b("approval-example.json")
    def test_only_selected_and_literal(self):
        r,o=preview(self.raw,self.plan)
        self.assertEqual((r["included"],r["omitted"]),([1,3],1));self.assertNotIn(b"Private draft",o)
        self.assertIn(b"&lt;b&gt;label&lt;/b&gt;",o);self.assertEqual(r["output_sha256"],h(o));authorize(r,self.ap)
    def test_edited_source_invalid(self):
        with self.assertRaisesRegex(ValueError,"approved byte"):preview(self.raw+b" ",self.plan)
    def test_changed_plan_needs_approval(self):
        p=json.loads(self.plan);p["include"]=[1,2];r,_=preview(self.raw,js(p))
        with self.assertRaisesRegex(ValueError,"approval must match"):authorize(r,self.ap)
    def test_invalid_indexes(self):
        for v in ([],[1,1],[4],[True]):
            p=json.loads(self.plan);p["include"]=v
            with self.assertRaises(ValueError):preview(self.raw,js(p))
    def test_plain_text(self):
        p=json.loads(self.plan);p["format"]="text";r,t=preview(self.raw,js(p))
        self.assertIn(b"Exchange 3",t);self.assertNotIn(b"Exchange 2",t)
    def test_cli_preview_and_no_content(self):
        r=subprocess.run([sys.executable,"-B","threadseal.py","sample.json","plan.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertFalse(json.loads(r.stdout)["output_written"])
        self.assertNotIn(b"gallery is open",r.stdout)
    def test_actual_output_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            q=Path(t)/"local.html";cmd=[sys.executable,"-B","threadseal.py","sample.json","plan.json","--output",str(q)]
            r=subprocess.run(cmd,cwd=P,capture_output=True);self.assertEqual(r.returncode,2);self.assertFalse(q.exists())
            cmd+=["--approval","approval-example.json"]
            r=subprocess.run(cmd,cwd=P,capture_output=True);self.assertEqual(r.returncode,0,r.stderr)
            exact=q.read_bytes();r=subprocess.run(cmd,cwd=P,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(q.read_bytes(),exact)
