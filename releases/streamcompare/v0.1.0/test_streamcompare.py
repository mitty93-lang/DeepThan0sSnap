import json, tempfile, subprocess,sys,hashlib,unittest
from pathlib import Path
from streamcompare import execute
def clone(p):
    for n in ("manifest.json","chat-example.sse","response-example.sse","message-example.sse"):(p/n).write_bytes(Path(n).read_bytes())
class Tests(unittest.TestCase):
    def test_cross_dialect(self):
        x=execute(Path("manifest.json"))
        actual=hashlib.sha256("Check the café display.The label is ready.".encode()).hexdigest()
        self.assertEqual([o["text_sha256"] for o in x["cases"]],[actual]*3)
        self.assertEqual([a["result"] for a in x["comparisons"]],["same_text"]*2)
    def test_changed_text(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"chat-example.sse";f.write_text(f.read_text().replace("café"," cafe"))
            x=execute(p/"manifest.json");self.assertFalse(x["passed"])
            self.assertEqual((x["cases"][0]["status"],x["comparisons"][0]["result"]),("text_mismatch","different_text"))
    def test_truncation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"chat-example.sse";f.write_text(f.read_text().split("data: [DONE]")[0])
            x=execute(p/"manifest.json")
            self.assertEqual((x["cases"][0]["status"],x["comparisons"][0]["result"]),("incomplete_capture","capture_unavailable"))
    def test_path_and_duplicate(self):
        for name in ("../chat-example.sse","/tmp/chat-example.sse"):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d);clone(p);f=p/"manifest.json";m=json.loads(f.read_text());m["cases"][0]["file"]=name;f.write_text(json.dumps(m))
                with self.assertRaises(ValueError):execute(f)
    def test_private_output(self):
        s=json.dumps(execute(Path("manifest.json")))
        self.assertNotIn("label is ready",s)
        self.assertNotIn("café",s)
    def test_cli(self):
        p=subprocess.run([sys.executable,"streamcompare.py","manifest.json"],check=True,capture_output=True,text=True)
        self.assertTrue(json.loads(p.stdout)["passed"])
