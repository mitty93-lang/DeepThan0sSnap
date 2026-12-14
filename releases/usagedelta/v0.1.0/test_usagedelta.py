import json
from pathlib import Path
import subprocess
import sys
import unittest
from usagedelta import differential,h
P=Path(__file__).parent
def b(n):return (P/n).read_bytes()
def js(x):return json.dumps(x).encode()
class Cases(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(b("plan.json"));self.old=b("previous.json");self.new=b("current.json");self.man=b("manifest.json")
    def do(self):return differential(js(self.p),self.old,self.new,self.man)
    def test_demo_transitions_and_clearance(self):
        r=self.do();items={x["row"]:x for x in r["review"]}
        self.assertEqual((r["previous_held_rows"],r["current_held_rows"]),(3,3))
        self.assertEqual((items[1]["category"],items[2]["category"],items[3]["category"]),("newly_held","finding_cleared","still_held"))
        self.assertIn("content_digest_mismatch",items[3]["reasons_added"])
        self.assertIn("duplicate_record",items[4]["current_reasons"])
    def test_row_locations_not_identifiers(self):
        raw=json.dumps(self.do())
        self.assertNotIn("internal-",raw);self.assertNotIn("subject-",raw)
        self.assertEqual(self.do()["split_summary"]["test"]["unchanged_clear"],1)
    def test_manifest_pin(self):
        self.man+=b" "
        with self.assertRaisesRegex(ValueError,"manifest digest"):self.do()
    def test_either_eligibility_pin(self):
        self.old+=b" "
        with self.assertRaisesRegex(ValueError,"eligibility digest"):self.do()
        self.old=b("previous.json");self.new+=b" "
        with self.assertRaisesRegex(ValueError,"eligibility digest"):self.do()
    def test_current_clean(self):
        m=json.loads(self.man);m["records"]=m["records"][1:2];self.man=js(m);self.p["manifest_sha256"]=h(self.man)
        self.assertTrue(self.do()["ready_under_current_snapshot"])
    def test_input_repeat_keys(self):
        self.new=b'{"eligible":{},"eligible":{}}';self.p["current_sha256"]=h(self.new)
        with self.assertRaisesRegex(ValueError,"duplicate JSON"):self.do()
    def test_actual_cli(self):
        r=subprocess.run([sys.executable,"-B","usagedelta.py","plan.json","previous.json","current.json","manifest.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,1,r.stderr);self.assertEqual(json.loads(r.stdout)["current_held_rows"],3)
