import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import consent_lane as c

P,H,R=(Path(n).read_bytes() for n in ("policy.json","history.json","records.json"))
AT="2026-12-13T09:00:00Z"


def enc(x):return json.dumps(x).encode()


class GateTests(unittest.TestCase):
    def test_sample_matches(self):
        report,rows=c.audit(P,H,R,AT)
        self.assertEqual(report,json.loads(Path("example-result.json").read_text()))
        self.assertEqual([x["id"] for x in rows],["record-a"])
        self.assertNotIn("subject",rows[0])
        self.assertNotIn("erosion",json.dumps(report))

    def test_withdrawal_exact_boundary(self):
        b,_=c.audit(P,H,R,"2026-12-13T00:00:00Z")
        self.assertEqual(b["counts"]["no_current_grant"],1)

    def test_regrant_does_not_resurrect(self):
        events=json.loads(H)+[{"subject":"B","route":"chat-app","action":"grant","at":"2026-12-13T01:00:00Z"}]
        _,rows=c.audit(P,enc(events),R,AT)
        self.assertEqual([x["id"] for x in rows],["record-a"])

    def test_repeated_grant_keeps_continuity(self):
        events=json.loads(H)+[{"subject":"A","route":"chat-app","action":"grant","at":"2026-12-12T13:00:00Z"}]
        _,rows=c.audit(P,enc(events),R,AT)
        self.assertEqual([x["id"] for x in rows],["record-a"])

    def test_retention_expiry(self):
        report,rows=c.audit(P,H,R,"2027-02-13T09:00:00Z")
        self.assertEqual(report["counts"]["expired"],3)
        self.assertFalse(rows)

    def test_unknown_route_and_future(self):
        records=json.loads(R)
        records[0]["route"]="unknown"
        records[1]["created_at"]="2027-02-13T01:00:00Z"
        report,_=c.audit(P,H,enc(records),AT)
        self.assertEqual((report["counts"]["unknown_route"],report["counts"]["future_record"]),(1,1))

    def test_api_opt_in_does_not_cross_route(self):
        policy=json.loads(P);policy["routes"][1]["eligible_types"]=["feedback"]
        result,_=c.audit(enc(policy),H,R,AT)
        self.assertEqual(next(x["disposition"] for x in result["dispositions"] if x["id"]=="record-c"),"no_current_grant")

    def test_ambiguous_consent_rejected(self):
        h=json.loads(H)
        h.append(dict(h[0],action="withdraw"))
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            c.audit(P,enc(h),R,AT)

    def test_duplicate_data_and_fields(self):
        r=json.loads(R)
        with self.assertRaises(ValueError):c.audit(P,H,enc(r+[r[0]]),AT)
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):c.audit(b'{"id":0,"id":1}',H,R,AT)

    def test_export_private_and_no_overwrite(self):
        _,records=c.audit(P,H,R,AT)
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"allowed.jsonl";c.export(p,records)
            if os.name=="posix":self.assertEqual(p.stat().st_mode&0o777,0o600)
            self.assertEqual(json.loads(p.read_text())["id"],"record-a")
            with self.assertRaises(FileExistsError):c.export(p,[])

    def test_historical_cli_cannot_export(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"allowed"
            r=subprocess.run([sys.executable,"consent_lane.py","policy.json","history.json","records.json","--as-of",AT,"--write-allowed",str(p)],capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(p.exists())

    def test_actual_cli_can_export_current_records(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);now=dt.datetime.now(dt.timezone.utc)
            date=lambda days:(now-dt.timedelta(days=days)).isoformat(timespec="seconds")
            row={"id":"test-id","subject":"x","route":"chat-app","kind":"prompt","created_at":date(1),"text":"Who wrote Hamlet?"}
            (p/"r").write_bytes(enc([row]))
            (p/"h").write_bytes(enc([dict(subject="x",route="chat-app",action="grant",at=date(2))]))
            out=subprocess.check_output([sys.executable,"consent_lane.py","policy.json",str(p/"h"),str(p/"r"),"--write-allowed",str(p/"out")])
            self.assertNotIn(b"Hamlet",out)
            self.assertEqual(json.loads((p/"out").read_text()),{"id":"test-id","kind":"prompt","text":"Who wrote Hamlet?"})
