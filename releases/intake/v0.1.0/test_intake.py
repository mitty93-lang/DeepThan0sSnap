"""DeepThan0sSnap intake tests. MIT."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from intake import CREDIT,export,merge,parse,validated,locator
R=Path(__file__).resolve().parent

class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.d=parse(R/"snapshot-v1.0.0.json")[0]

    def test_bundled_counts(self):
        self.assertEqual(len(self.d["records"]),101)
        entries=[json.loads(x) for x in export(self.d,"offering",with_sources=True).splitlines()]
        self.assertEqual(len(entries),19)
        self.assertTrue(all(e["sources"] for e in entries))
        self.assertTrue(all(s["verification"]=="handoff_reference" for e in entries for s in e["sources"]))

    def test_order_and_provider(self):
        shuffled=copy.deepcopy(self.d);shuffled["records"].reverse()
        self.assertEqual(export(shuffled),export(self.d))
        self.assertEqual(export(self.d,"offering","provider-not-present"),"")
        self.assertTrue(all("deepseek" in json.loads(x)["provider"].lower()
                            for x in export(self.d,"offering","DeepSeek").splitlines()))

    def test_dangling_reference(self):
        self.d["records"][0]["related_ids"].append("DS-D-99")
        with self.assertRaisesRegex(ValueError,"unresolved"):validated(self.d)

    def test_duplicate_record(self):
        self.d["records"].append(self.d["records"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):validated(self.d)

    def test_link_validation(self):
        for link in ("http://example.org","https://secret@example.org","https://example.org/?token=secret","https://example.org:443/"):
            with self.subTest(link=link),self.assertRaises(ValueError):locator(link)

    def inputs(self):
        c={"schema":"deepseek-market-catalogue-v1","project":"x","version":"1.0.0","snapshot_date":"2026-12-12",
           "domains":[{"id":"DS-D-01","name":"API models","evidence_ids":["DS-EVD-0001"],"notes":"not-public"}],
           "capabilities":[],"offerings":[],"workstreams":[],"development_queue":[]}
        s={"schema":"deepseek-evidence-register-v1","project":"x","version":"1.0.0",
           "records":[{"id":"DS-EVD-0001","title":"Reference","publisher":"Example","url":"https://example.org/docs","facts":"not-public"}]}
        return c,s

    def test_allowlisted_fields(self):
        c,s=self.inputs();x=merge(c,s,"a"*64,"b"*64)
        self.assertEqual(len(x["records"]),2)
        self.assertNotIn("not-public",export(x))
        self.assertEqual(x["input_sha256"]["catalogue"],"a"*64)

    def test_version_mismatch(self):
        c,s=self.inputs();s["version"]="2.0.0"
        with self.assertRaisesRegex(ValueError,"version"):merge(c,s,"a"*64,"b"*64)

    def test_cli_and_duplicates(self):
        cmd=[sys.executable,str(R/"intake.py"),"export"]
        p=subprocess.run(cmd+[str(R/"snapshot-v1.0.0.json"),"--kind","offering"],text=True,capture_output=True,check=True)
        self.assertIn(CREDIT,p.stderr)
        self.assertEqual(len(p.stdout.splitlines()),19)
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"a.json";f.write_text('{"schema":"a","schema":"b"}')
            p=subprocess.run(cmd+[str(f)],capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
