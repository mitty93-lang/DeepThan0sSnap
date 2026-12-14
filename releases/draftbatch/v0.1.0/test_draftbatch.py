import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from draftbatch import approved_zip,review,digest

P=Path(__file__).parent
def raw(n): return (P/n).read_bytes()
class DraftBatch(unittest.TestCase):
    def setUp(self): self.plan=raw("plan.json");self.approval=json.loads(raw("approval-example.json"))
    def test_handwritten_result(self):
        r,files=review(self.plan,P)
        self.assertTrue(r["all_clean"])
        self.assertEqual(files["note.txt"],b"Use two cards.\nBring the notebook.\nMeet Friday.\n")
        self.assertEqual(files["agenda.md"],b"# Workshop agenda\n\nBring a pencil.\nClose on time.\n")
        a=approved_zip(self.approval,r,files)
        self.assertEqual(a,approved_zip(self.approval,r,files))
        with ZipFile(io.BytesIO(a)) as f: self.assertEqual(f.read("note.txt"),files["note.txt"])
    def test_wrong_output_pin_refused(self):
        r,files=review(self.plan,P)
        self.approval["outputs"]["note.txt"]="0"*64
        with self.assertRaisesRegex(ValueError,"exactly match"): approved_zip(self.approval,r,files)
    def test_conflicted_batch_withholds_export(self):
        spec=json.loads(self.plan)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for part in P.iterdir():
                if part.suffix in (".md",".txt"): shutil.copyfile(part,root/part.name)
            c=b"Use three cards.\nBring the notebook.\nMeet Friday.\n"
            (root/"note-current.txt").write_bytes(c);spec["items"][0]["current"]["sha256"]=digest(c)
            r,files=review(json.dumps(spec).encode(),root)
            self.assertFalse(r["all_clean"]);self.assertEqual(set(files),{"agenda.md"})
            with self.assertRaisesRegex(ValueError,"all reported conflicts"): approved_zip(self.approval,r,files)
    def test_bad_input_pin(self):
        spec=json.loads(self.plan);spec["items"][0]["base"]["sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"digest mismatch"): review(json.dumps(spec).encode(),P)
    def test_traversal_and_case_collision_refused(self):
        spec=json.loads(self.plan);spec["items"][0]["base"]["file"]="../note-base.txt"
        with self.assertRaisesRegex(ValueError,"invalid plain-text filename"): review(json.dumps(spec).encode(),P)
        spec=json.loads(self.plan)
        spec["items"][0]["output"]="Agenda.md"
        with self.assertRaisesRegex(ValueError,"duplicate"): review(json.dumps(spec).encode(),P)
    def test_real_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t)/"release.zip"
            cmd=[sys.executable,"-B","draftbatch.py","plan.json",".","--approval","approval-example.json","--output-zip",str(dest)]
            a=subprocess.run(cmd,cwd=P,capture_output=True)
            self.assertEqual(a.returncode,0,a.stderr); before=dest.read_bytes()
            b=subprocess.run(cmd,cwd=P,capture_output=True)
            self.assertEqual(b.returncode,2,b.stdout);self.assertEqual(dest.read_bytes(),before)
