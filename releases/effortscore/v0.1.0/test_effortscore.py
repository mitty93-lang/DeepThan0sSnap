import json,subprocess,sys,unittest
from pathlib import Path
from effortscore import decide
def ex():return json.loads(Path("example.json").read_bytes())
def go(x):return decide(json.dumps(x).encode())
class Checks(unittest.TestCase):
    def test_choice(self):
        a=go(ex());self.assertEqual(a["recommended_profile"],"brief")
        b=next(x for x in a["profiles"] if x["profile"]=="brief")
        self.assertEqual((b["p95_ms"],b["mean_output_tokens_exact"],b["passed"]),(980,"80",4))
    def test_no_profile(self):
        a=ex();a["maximum_p95_ms"]=1
        self.assertIsNone(go(a)["recommended_profile"])
    def test_matching(self):
        a=ex();a["measures"].pop()
        with self.assertRaises(ValueError):go(a)
        a=ex();a["measures"].append(a["measures"][0])
        with self.assertRaises(ValueError):go(a)
    def test_percentile_independent(self):
        a=ex(); a["profiles"]=["x","y"]; a["measures"]=[]
        for p in ("x","y"):
            a["measures"] += [dict(profile=p,case=f"case{i}",latency_ms=i,output_tokens=2,passed=True) for i in range(1,21)]
        o=go(a); self.assertTrue(all(x["p95_ms"]==19 for x in o["profiles"]))
        self.assertEqual(o["recommended_profile"],"x")
    def test_exact_threshold(self):
        a=ex();a["minimum_pass_basis_points"]=5000;a["maximum_mean_output_tokens"]=20
        self.assertEqual(go(a)["recommended_profile"],"off")
        a["minimum_pass_basis_points"]=5001
        self.assertIsNone(go(a)["recommended_profile"])
    def test_cli(self):
        p=subprocess.run([sys.executable,"effortscore.py","example.json"],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(p.stdout)["recommended_profile"],"brief")
