import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from lifecyclespan import horizon

RAW=Path("versionroute-routes.json").read_bytes()
ROUTES=json.loads(RAW)
HORIZON=json.loads(Path("example.json").read_text())
DIGEST=hashlib.sha256(RAW).hexdigest()

class Span(unittest.TestCase):
    def test_oracle_32_and_2_days(self):
        r=horizon(ROUTES,HORIZON)
        self.assertEqual((r["durations_seconds"]["active"],r["durations_seconds"]["gap"]),(32*86400,2*86400))
        self.assertEqual(sum(r["durations_seconds"].values()),34*86400)
    def test_handoff(self):
        r=horizon(ROUTES,HORIZON)
        self.assertEqual(r["active_snapshot_handoffs"],[dict(at="2026-12-01T00:00:00Z",previous="fast-202610",next="fast-202612")])
    def test_alias_retirement_not_followed(self):
        r=horizon(ROUTES,dict(HORIZON,model="legacy-chat"))
        self.assertEqual((r["durations_seconds"]["alias"],r["durations_seconds"]["retired"]),(86400,31*86400))
    def test_half_open_exact_endpoint(self):
        r=horizon(ROUTES,dict(HORIZON,until="2027-01-01T00:00:00Z"))
        self.assertEqual((r["disposition"],r["durations_seconds"]["gap"]),("pass",0))
    def test_overlap_invalid(self):
        with self.assertRaises(ValueError): horizon(ROUTES+[ROUTES[1]],HORIZON)
    def test_missing_scope_not_mapped_elsewhere(self):
        r=horizon(ROUTES,dict(HORIZON,scope="elsewhere"))
        self.assertEqual((r["disposition"],r["durations_seconds"]["gap"]),("hold",34*86400))
    def test_cli_exact_and_wrong_hash(self):
        base=[sys.executable,"-B","lifecyclespan.py","versionroute-routes.json","example.json","--routes-sha256"]
        result=subprocess.run(base+[DIGEST],capture_output=True)
        self.assertEqual((result.returncode,result.stdout),(1,Path("EXPECTED.json").read_bytes()))
        self.assertEqual(subprocess.run(base+["0"*64],capture_output=True).returncode,2)
