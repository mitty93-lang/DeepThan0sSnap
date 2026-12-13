import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import harness as h


MAN = Path("example-plugin.json").read_bytes()
DOC = Path("example-document.md").read_bytes()


class Tests(unittest.TestCase):
    def setUp(self):
        self.install = h.install(MAN, h.review(MAN)["review_sha256"])

    def test_roundtrip(self):
        self.assertEqual(h.receipt(h.encode(self.install)), self.install)

    def test_canonical_pin(self):
        self.assertEqual(h.review(MAN)["review_sha256"], h.review(h.encode(json.loads(MAN)))["review_sha256"])

    def test_extra_or_executable_keys(self):
        for candidate in [
            {**json.loads(MAN), "command": "echo blocked"},
            json.loads(MAN.replace(b'"builtin":"count"', b'"builtin":"open-file"')),
            json.loads(MAN.replace(b'"limit":1', b'"limit":true'))
        ]:
            with self.assertRaises(ValueError):
                h.review(h.encode(candidate))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            h.review(b'{"id":"a","id":"b"}')

    def test_hash_binding(self):
        p = h.plan(self.install, "outLine headings", DOC)
        for t, raw, explicit in [
            ("outLine headings", DOC + b" ", None), ("outline heading", DOC, None), ("outLine headings", DOC, "statistics")
        ]:
            with self.assertRaisesRegex(ValueError, "Confirmation"):
                h.execute(self.install, t, raw, p["approval_sha256"], explicit)
        with self.assertRaises(ValueError):
            h.install(MAN.replace(b"Reading Desk", b"Altered"), h.review(MAN)["review_sha256"])

    def test_receipt_tampering(self):
        with self.assertRaisesRegex(ValueError, "Confirmation"):
            h.receipt(h.encode(self.install).replace(b"Reading Desk", b"Altered"))

    def test_refuses_ambiguity_and_unapproved_id(self):
        for task in ("outline statistics", "unknown task"):
            with self.assertRaisesRegex(ValueError, "No unique"):
                h.plan(self.install, task, DOC)
        with self.assertRaisesRegex(ValueError, "not present"):
            h.plan(self.install, "unknown task", DOC, "unapproved")

    def test_outline_excludes_code(self):
        task = "outline"; p = h.plan(self.install, task, DOC)
        result = h.execute(self.install, task, DOC, p["approval_sha256"])
        self.assertEqual(result["result"], [
            {"heading": "Community garden", "level": 1, "line": 1},
            {"heading": "Next workshop", "level": 2, "line": 4}
        ])

    def test_count_and_term_tie(self):
        for action, result in (("statistics", {"characters":12,"lines":1,"words":2}),
                               ("topic-index", [{"term":"alpha","count":1},{"term":"beta","count":1}])):
            doc = b"alpha   beta"
            p = h.plan(self.install,"explicit",doc,action)
            self.assertEqual(h.execute(self.install,"explicit",doc,p["approval_sha256"],action)["result"], result)

    def test_invalid_document(self):
        with self.assertRaises(ValueError):
            h.plan(self.install,"outline",b"x"*(h.MAX_TEXT+1))
        with self.assertRaises(UnicodeDecodeError):
            h.plan(self.install,"outline",b"\xff")

    def test_cli_lifecycle(self):
        cmd=[sys.executable,"harness.py"]
        with tempfile.TemporaryDirectory() as d:
            rec=str(Path(d)/"receipt.json")
            r=json.loads(subprocess.check_output(cmd+["review","example-plugin.json"]))
            install=cmd+["install","example-plugin.json",rec,"--confirm",r["review_sha256"]]
            subprocess.check_output(install)
            self.assertEqual(subprocess.run(install,capture_output=True).returncode,2)
            p=json.loads(subprocess.check_output(cmd+["plan",rec,"outline"],input=DOC))
            got=json.loads(subprocess.check_output(cmd+["run",rec,"outline","--confirm",p["approval_sha256"]],input=DOC))
            self.assertEqual(len(got["result"]), 2)


if __name__ == "__main__":
    unittest.main()
