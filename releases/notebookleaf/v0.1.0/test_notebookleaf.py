from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import unittest
from notebookleaf import reading_copy
N=json.loads(Path("session.ipynb").read_bytes())
R=json.loads(Path("review.json").read_bytes())
class Leaf(unittest.TestCase):
    def test_selection_order(self):
        r=reading_copy(N,R)
        self.assertLess(r.index('data-cell="decision"'),r.index('data-cell="intro"'))
    def test_markup_escaped(self):
        r=reading_copy(N,R)
        self.assertIn("&lt;draft&gt;",r)
        self.assertNotIn("<a ",r)
    def test_code_and_unselected_excluded(self):
        r=reading_copy(N,R)
        self.assertNotIn("program-only",r);self.assertNotIn("rough note",r)
    def test_code_selection_denied(self):
        with self.assertRaises(ValueError): reading_copy(N,dict(R,cells=["work"]))
    def test_missing_denied(self):
        with self.assertRaises(ValueError): reading_copy(N,dict(R,cells=["absent"]))
    def test_duplicate_stable_id(self):
        d=deepcopy(N); d["cells"].append(d["cells"][0])
        with self.assertRaises(ValueError): reading_copy(d,R)
    def test_run_cli(self):
        b=[sys.executable,"-B","notebookleaf.py","session.ipynb"]
        for filename,code in (("review.json",0),("rejected.json",2)):
            c=subprocess.run(b+[filename],capture_output=True)
            self.assertEqual(c.returncode,code)
