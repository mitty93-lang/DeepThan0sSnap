import hashlib
from itertools import permutations
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from draftmerge import merge

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def test_independent_disjoint_edit_oracle(self):
        base=[f"UNIQUE line {i}\n" for i in range(12)]
        pack=lambda raw:"".join(raw).encode()
        for i,j in permutations(range(len(base)),2):
            given=list(base); current=list(base); expected=list(base)
            given[i]=expected[i]="approved\n"
            current[j]=expected[j]="parallel copy\n"
            r,result=merge(pack(base),pack(given),pack(current))
            self.assertTrue(r["clean_merge"])
            self.assertEqual(result,pack(expected))
    def test_repeated_context_and_two_insertions(self):
        r,n=merge(b"a\na\na\na\nz\n",b"a\nchange\na\na\nz\n",b"a\na\na\na\nupdated\n")
        self.assertFalse(r["clean_merge"]);self.assertIsNone(n)
        self.assertTrue(any(e["reason"]=="repeated_base_context" for e in r["conflicts"]))
        r,n=merge(b"a\nb\n",b"a\nx\nb\n",b"a\ny\nb\n")
        self.assertEqual(r["conflicts"][0]["reason"],"overlap")
    def test_overlapping_and_same_changes(self):
        _,n=merge(b"a\nold\nc\n",b"a\nnew\nc\n",b"a\nother\nc\n")
        self.assertIsNone(n)
        r,n=merge(b"a\nb\n",b"a\nb\nx\n",b"a\nb\nx\n")
        self.assertEqual(n,b"a\nb\nx\n")
        self.assertEqual(r["merged_sha256"],hashlib.sha256(n).hexdigest())
    def test_newline_and_removal(self):
        bom=b"\xef\xbb\xbf"
        _,n=merge(bom+b"a\r\nb\r\nc\r\n",bom+b"b\r\nc\r\n",bom+b"a\r\nb\r\nZ\r\n")
        self.assertEqual(n,bom+b"b\r\nZ\r\n")
        with self.assertRaises(ValueError): merge(b"a\r\n",b"a\n",b"a\n")
    def test_edge_insertion(self):
        _,n=merge(b"x\ny\nz\n",b"x\nREVISED\nz\n",b"x\nnew\ny\nz\n")
        self.assertEqual(n,b"x\nnew\nREVISED\nz\n")
    def test_actual_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"new.txt"
            a=[sys.executable,str(D/"draftmerge.py"),str(D/"base.txt"),str(D/"reviewed.txt"),str(D/"current.txt"),str(f)]
            r=subprocess.check_output(a)
            self.assertEqual(json.loads(r),json.loads((D/"EXPECTED.json").read_text()))
            self.assertEqual(f.read_bytes(),b"# Exhibit preparation\nUse two cards for the foyer.\nBring the ledger for Saturday.\nSend the courtesy reminder on Friday.\n")
            self.assertEqual(subprocess.run(a,capture_output=True).returncode,2)

if __name__=="__main__":
    unittest.main()
