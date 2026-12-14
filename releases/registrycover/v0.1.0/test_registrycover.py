import itertools
from functools import reduce
import json
from pathlib import Path
import subprocess
import sys
import unittest
from registrycover import cover,minimum_masks

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def test_exhaustive_minimum_and_order(self):
        # Independent subset enumeration for every 3-model, 3-workload coverage matrix.
        for ms in itertools.product(range(8),repeat=3):
            pairs=list(zip("abc",ms))
            target=ms[0]|ms[1]|ms[2]
            result=next(tuple(x for x,_ in combo)
                for n in range(4) for combo in itertools.combinations(pairs,n)
                if reduce(lambda u,p:u|p[1],combo,0)==target)
            self.assertEqual(minimum_masks(dict(reversed(pairs))),result)
    def test_greedy_counterexample(self):
        self.assertEqual(minimum_masks({"A":0b001111,"B":0b010011,"C":0b101100}),("B","C"))
    def current(self):
        return (json.loads((D/"modelledger-example.json").read_text()),
                json.loads((D/"example-jobs.json").read_text()))
    def test_voice_fixture_and_export(self):
        reg,jobs=self.current()
        expected=("cmu-flite-slt","pocketsphinx-en-us")
        self.assertEqual(cover(reg,jobs)["selected_models"],expected)
        self.assertEqual(cover({"object":"list","data":reg["models"]},jobs)["selected_models"],expected)
    def test_missing_budget_and_partial_plan(self):
        reg,jobs=self.current()
        jobs["workloads"][0]["output_tokens"]=128
        out=cover(reg,jobs)
        self.assertFalse(out["all_workloads_covered"])
        self.assertEqual(out["missing_workloads"],["read-aloud"])
        self.assertEqual(out["selected_models"],("pocketsphinx-en-us",))
        self.assertEqual(out["workloads"][0]["exclusion_counts"]["unknown_output_limit"],2)
    def test_combined_limit_and_faults(self):
        reg,jobs=self.current()
        reg["models"][1].update(context_window=10,max_output_tokens=8)
        jobs["workloads"][0].update(input_tokens=6,output_tokens=5)
        self.assertFalse(cover(reg,jobs)["all_workloads_covered"])
        jobs["workloads"][0]["output_tokens"]=4
        self.assertTrue(cover(reg,jobs)["all_workloads_covered"])
        reg["models"].append(reg["models"][0])
        with self.assertRaises(ValueError): cover(reg,jobs)
    def test_actual_cli(self):
        r=subprocess.check_output([sys.executable,str(D/"registrycover.py"),str(D/"modelledger-example.json"),str(D/"example-jobs.json")])
        self.assertEqual(r,(D/"EXPECTED.json").read_bytes())


if __name__=="__main__":
    unittest.main()
