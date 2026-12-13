import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from fractions import Fraction
from service_receipt import reconcile,rounds


def source(name):
    return json.loads(Path("sample-"+name+".json").read_text())


def packed(x):
    return json.dumps(x).encode()


def run(rate=None,usage=None,statement=None):
    return reconcile(*(packed(a if a is not None else source(k)) for a,k in
                       zip((rate,usage,statement),("tariffs","usage","statement"))))


class Tests(unittest.TestCase):
    def test_all_meters_reconciled(self):
        o=run()
        self.assertTrue(o["reconciled"])
        self.assertEqual(o["services"]["asr"]["calculated"],"0.029000")
        self.assertEqual(o["services"]["ocr"]["calculated"],"0.022500")
        self.assertEqual(o["services"]["tts"]["calculated"],"0.045000")
        self.assertEqual(next(x for x in o["usage"] if x["id"]=="search-failed")["billable_units"],0)

    def test_statement_difference(self):
        bill=source("statement");bill["totals"]["ocr"]="0.025000"
        o=run(statement=bill)
        self.assertFalse(o["reconciled"])
        self.assertEqual(o["services"]["ocr"]["difference"],"0.002500")

    def test_statement_line_missing(self):
        bill=source("statement");del bill["totals"]["search"]
        self.assertEqual(run(statement=bill)["services"]["search"]["status"],"missing_statement_line")

    def test_charge_without_usage(self):
        use=[x for x in source("usage") if x["service"]!="fetch"]
        self.assertEqual(run(usage=use)["services"]["fetch"]["status"],"no_usage")

    def test_zero_charge_omitted(self):
        use=[x for x in source("usage") if x["id"]!="search-01"]
        bill=source("statement");del bill["totals"]["search"]
        self.assertTrue(run(usage=use,statement=bill)["reconciled"])

    def test_revision_boundary(self):
        tariffs=source("tariffs")
        first=tariffs[0]; second=dict(first,id="second",effective_from="2026-12-13T12:00:00Z",amount="1.00")
        first["effective_until"]="2026-12-13T12:00:00Z"
        o=run(rate=[*tariffs,second])
        self.assertEqual(o["services"]["search"]["calculated"],"0.001000")

    def test_overlap_rejected(self):
        t=source("tariffs")
        with self.assertRaisesRegex(ValueError,"overlap"):
            run(rate=t+[dict(t[0],id="bad")])

    def test_exact_round_once(self):
        self.assertEqual(rounds(Fraction("0.005"),2),1)
        bill=source("statement");bill["rounding_places"]=2;bill["totals"]={"ocr":"0.01"}
        u=next(x for x in source("usage") if x["service"]=="ocr")
        use=[dict(u,id=str(i),quantity=12) for i in range(2)]
        self.assertTrue(run(usage=use,statement=bill)["reconciled"])

    def test_endpoint_and_bad_meter(self):
        for field,value in (("endpoint","embedded"),("quantity",2),("successful",1),("quantity",True)):
            u=source("usage");u[0][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                run(usage=u)

    def test_dates_and_currencies(self):
        t=source("tariffs");t[0]["currency"]="EUR"
        with self.assertRaisesRegex(ValueError,"currencies"):
            run(rate=t)
        u=source("usage");u[0]["at"]="2026-12-14T00:00:00Z"
        with self.assertRaisesRegex(ValueError,"scope"):
            run(usage=u)

    def test_duplicate_rows_and_fields(self):
        u=source("usage")
        with self.assertRaisesRegex(ValueError,"Duplicate usage"):
            run(usage=u+[u[0]])
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            reconcile(b'{"x":0,"x":1}',b'[]',b'{}')

    def test_actual_cli_expected_output(self):
        out=subprocess.check_output([sys.executable,"service_receipt.py","sample-tariffs.json","sample-usage.json","sample-statement.json"])
        r=json.loads(out)
        self.assertEqual(r,source("result"))
        self.assertEqual(r["sha256"]["usage"],hashlib.sha256(Path("sample-usage.json").read_bytes()).hexdigest())

    def test_cli_malformed_input(self):
        r=subprocess.run([sys.executable,"service_receipt.py","sample-usage.json","sample-usage.json","sample-statement.json"],capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertFalse(r.stdout)
