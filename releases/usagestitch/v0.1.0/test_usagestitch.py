import json
from pathlib import Path
import subprocess
import sys
import unittest
from usagestitch import stitch,digest

P=Path(__file__).parent
def raw(n): return (P/n).read_bytes()
def dumps(v): return json.dumps(v).encode()
class UsageStitch(unittest.TestCase):
    def setUp(self):
        self.groups={k:raw(k+".json") for k in ("collector-a","collector-b")}
        self.bill=raw("sample-statement.json")
    def run_stitch(self, repin=False):
        plan=dumps({"segments":[{"label":k,"sha256":digest(v)} for k,v in self.groups.items()]}) if repin else raw("plan.json")
        return stitch(plan,self.groups,raw("sample-tariffs.json"),self.bill)
    def test_independent_amounts(self):
        r=self.run_stitch()
        self.assertEqual((r["observations"],r["unique_events"],r["duplicates_removed"]),(8,6,2))
        self.assertEqual(r["event_sources"]["ocr-01"],["collector-a","collector-b"])
        self.assertTrue(r["reconciliation"]["reconciled"])
        self.assertEqual(r["reconciliation"]["services"]["asr"]["calculated"],"0.029000")
        self.assertEqual(r["reconciliation"]["services"]["ocr"]["calculated"],"0.022500")
    def test_plan_pin_mismatch(self):
        self.groups["collector-a"]+=b" "
        with self.assertRaisesRegex(ValueError,"digest mismatch"): self.run_stitch()
    def test_conflicting_event_fails(self):
        rows=json.loads(self.groups["collector-b"]); rows[0]["quantity"]+=1
        self.groups["collector-b"]=dumps(rows)
        with self.assertRaisesRegex(ValueError,"conflicting overlap"): self.run_stitch(True)
    def test_within_segment_replay_fails(self):
        rows=json.loads(self.groups["collector-a"]); rows.append(rows[0])
        self.groups["collector-a"]=dumps(rows)
        with self.assertRaisesRegex(ValueError,"within-segment duplicate"): self.run_stitch(True)
    def test_missing_segment_fails(self):
        del self.groups["collector-a"]
        with self.assertRaisesRegex(ValueError,"exactly match"): self.run_stitch()
    def test_tts_defect_visible(self):
        bill=json.loads(self.bill); bill["totals"]["tts"]="0.050000"; self.bill=dumps(bill)
        r=self.run_stitch()["reconciliation"]
        self.assertFalse(r["reconciled"])
        self.assertEqual(r["services"]["tts"]["difference"],"0.005000")
    def test_real_cli_and_order_invariant(self):
        args=["--segment","collector-a=collector-a.json","--segment","collector-b=collector-b.json"]
        cmd=[sys.executable,"-B","usagestitch.py","plan.json","sample-tariffs.json","sample-statement.json"]
        a=subprocess.run(cmd+args,cwd=P,capture_output=True)
        b=subprocess.run(cmd+args[2:]+args[:2],cwd=P,capture_output=True)
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(a.stdout,b.stdout)
