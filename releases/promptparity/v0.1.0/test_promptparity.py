import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from promptparity import compare,changed

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def setUp(self):
        self.a=(D/"before.json").read_bytes()
        self.b=(D/"after.json").read_bytes()
    def test_reference_region_and_digest(self):
        r=compare(self.a,self.b)
        self.assertFalse(r["pass"])
        d=r["changed_region"]
        self.assertEqual((d["shared_prefix_tokens"],d["shared_suffix_tokens"]),(1,2))
        self.assertEqual(d["before_range"],[1,2])
        self.assertEqual(d["after_range"],[1,3])
        self.assertEqual(d["after_changed_sha256"],hashlib.sha256(bytes.fromhex("0000005d0000005e")).hexdigest())
    def test_overlap_and_pure_insertion(self):
        for a,b,regions in [([1,1],[1,1,1],([2,2],[2,3])),([1,2,3],[1,3],([1,2],[1,1])),
                            ([1,2],[3,2],([0,1],[0,1]))]:
            r=changed(a,b)
            self.assertEqual((r["before_range"],r["after_range"]),regions)
    def test_exact_and_summary_not_certified(self):
        self.assertTrue(compare(self.a,self.a)["pass"])
        d=json.loads(self.a)
        del d["prompt"],d["token_ids"]
        self.assertEqual(compare(self.a,json.dumps(d).encode())["findings"],
                         ["prompt_bytes_not_supplied","token_ids_not_supplied"])
    def test_different_tokenizer_no_numeric_id_diff(self):
        d=json.loads(self.b)
        d["tokenizer_sha256"]="b"*64
        r=compare(self.a,json.dumps(d).encode())
        self.assertFalse(r["comparable_token_ids"])
        self.assertIsNone(r["changed_region"])
    def test_integrity_and_budget(self):
        d=json.loads(self.a)
        d["fits"]=False
        with self.assertRaisesRegex(ValueError,"contradictory"):
            compare(self.a,json.dumps(d).encode())
        d=json.loads(self.a);d["prompt"]="altered"
        with self.assertRaisesRegex(ValueError,"declared SHA"):
            compare(self.a,json.dumps(d).encode())
        d=json.loads(self.a);d.update(context_tokens=18,fits=False,excess_tokens=2)
        n=compare(self.a,json.dumps(d).encode())
        self.assertIn("at_least_one_capture_over_budget",n["findings"])
    def test_real_cli(self):
        run=subprocess.run([sys.executable,str(D/"promptparity.py"),str(D/"before.json"),str(D/"after.json")],capture_output=True)
        self.assertEqual(run.returncode,1)
        self.assertEqual(run.stdout,(D/"EXPECTED.json").read_bytes())
        self.assertNotIn(b"A sample question",run.stdout)

if __name__=="__main__":
    unittest.main()
