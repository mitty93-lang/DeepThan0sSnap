import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from pageledger import execute
def clone(p):
    for n in ("manifest.json","before.jsonl","after.jsonl"):(p/n).write_bytes(Path(n).read_bytes())
class Tests(unittest.TestCase):
    def test_live_sample_capture(self):
        o=execute(Path("manifest.json"))
        self.assertEqual((o["ready"],o["changed_source_documents"]),(True,["word.docx"]))
        self.assertEqual({r["after"]["method"] for r in o["units"]},{"pdf_text_layer","tesseract","office_xml"})
        self.assertEqual(len(o["units"]),6);self.assertIn("worksheet",{r["kind"] for r in o["units"]})
    def test_unit_removal_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"after.jsonl"
            f.write_bytes(b"\n".join(r for r in f.read_bytes().splitlines() if json.loads(r)["document"]["name"]!="scan.pdf")+b"\n")
            self.assertFalse(execute(p/"manifest.json")["ready"])
    def test_approved_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"before.jsonl";f.write_bytes(f.read_bytes()+b"\n")
            with self.assertRaises(ValueError):execute(p/"manifest.json")
    def test_repeat_detection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"after.jsonl";old=f.read_bytes();f.write_bytes(old+old.splitlines()[0]+b"\n")
            with self.assertRaises(ValueError):execute(p/"manifest.json")
    def test_missing_approved_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);(p/"after.jsonl").write_bytes((p/"before.jsonl").read_bytes())
            self.assertFalse(execute(p/"manifest.json")["ready"])
    def test_cli_digests_only(self):
        p=subprocess.run([sys.executable,"pageledger.py","manifest.json"],capture_output=True,text=True,check=True)
        self.assertNotIn("Approved revised word sample",p.stdout)
