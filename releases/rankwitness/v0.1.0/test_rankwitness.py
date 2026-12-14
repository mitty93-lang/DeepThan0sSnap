import json
import subprocess
import sys
import unittest
from pathlib import Path
from rankwitness import compare,strict_object

SAMPLE=json.loads(Path("example.json").read_text())

class Ranking(unittest.TestCase):
    def test_independent_known_order(self):
        q=compare(SAMPLE)["queries"]["archival-maps"]
        self.assertEqual(q["candidate"]["ndcg"],1.0)
        self.assertAlmostEqual(q["baseline"]["ndcg"],0.58688267)
    def test_unjudged_is_not_irrelevant(self):
        r=compare(SAMPLE)
        self.assertEqual(r["paired_queries"],1)
        self.assertEqual(r["queries"]["licensed-poster-assets"]["candidate"]["unjudged_positions"],[2])
        self.assertIsNone(r["queries"]["licensed-poster-assets"]["ndcg_delta"])
    def test_duplicate_cannot_inflate_recall_or_ndcg(self):
        q=dict(SAMPLE["queries"][0],candidate=["atlas","atlas","guide"])
        c=compare({"k":3,"queries":[q]})["queries"]["archival-maps"]["candidate"]
        self.assertEqual(c["duplicate_positions"],[2])
        self.assertEqual(c["recall"],1.0)
        self.assertLess(c["ndcg"],1)
    def test_no_positives(self):
        q=dict(SAMPLE["queries"][0],candidate=["atlas"],baseline=["atlas"],judgments={"atlas":0})
        r=compare({"k":1,"queries":[q]})
        self.assertIsNone(r["mean_paired_ndcg_delta"])
    def test_top_k_only(self):
        q=dict(SAMPLE["queries"][0],candidate=["atlas","unseen"],baseline=["atlas"])
        self.assertEqual(compare({"k":1,"queries":[q]})["disposition"],"pass")
    def test_bad_grades_and_duplicate_keys(self):
        with self.assertRaises(ValueError):
            compare({"k":1,"queries":[dict(SAMPLE["queries"][0],judgments={"atlas":True})]})
        with self.assertRaises(ValueError):
            json.loads('{"a":1,"a":2}',object_pairs_hook=strict_object)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","rankwitness.py","example.json"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(1,Path("EXPECTED.json").read_bytes()))
