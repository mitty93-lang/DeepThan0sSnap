import json
from pathlib import Path
import subprocess
import sys
import unittest
import prompt_privacy as m

POL=Path("policy.json").read_bytes()
SAMPLE=Path("example.jsonl").read_bytes()


def example(text,direction="output",emit=True,policy=POL):
    r={"id":"x","direction":direction,"text":text}
    return m.audit(json.dumps(r).encode(),policy,emit)["records"][0]


class Rules(unittest.TestCase):
    def test_period_after_email(self):
        o=example("Receipt for support@example.org.")
        self.assertEqual(o["text"],"Receipt for [REDACTED].")
        self.assertEqual(o["action"],"redact")

    def test_multiple_redactions(self):
        o=example("x@example.org, y@example.org")
        self.assertEqual(o["text"],"[REDACTED], [REDACTED]")
        self.assertEqual(o["signals"][0]["matches"],2)

    def test_ascii_email_not_partial_suffix(self):
        self.assertEqual(example("a@example.community-domain")["action"],"allow")

    def test_declined_content_never_printed(self):
        o=example("INTERNAL draft with a@example.org.")
        self.assertEqual(o["action"],"review")
        self.assertNotIn("text",o)
        self.assertNotIn("a@example.org",json.dumps(o))

    def test_normalized_literal_scope(self):
        self.assertEqual(example("Ｉｎｔｅｒｎａｌ\n  DRAFT")["action"],"review")
        self.assertEqual(example("internal draft","input")["action"],"allow")
        self.assertEqual(example("internal drafting")["action"],"allow")

    def test_sample_card_detector(self):
        o=example("Test number 4111-1111-1111-1111")
        self.assertEqual(o["action"],"refuse")
        self.assertNotIn("4111",json.dumps(o))
        self.assertEqual(example("Test number 4111-1111-1111-1112")["action"],"allow")

    def test_dominant_policy(self):
        o=example("Internal draft: support@example.org 4111 1111 1111 1111")
        self.assertEqual(o["action"],"refuse")
        self.assertEqual(len(o["signals"]),3)
        self.assertNotIn("text",o)

    def test_default_omits_all_original_text(self):
        o=example("Plain note",emit=False)
        self.assertNotIn("text",o)

    def test_opaque_id_and_duplicates(self):
        single=b'{"id":"x","direction":"output","text":"safe"}'
        for sample in (single+b'\n'+single,b'{"id":"x","id":"y","direction":"input","text":""}',
                       b'{"id":"a@example.org","direction":"input","text":""}'):
            with self.subTest(sample=sample),self.assertRaises(ValueError):
                m.audit(sample,POL)

    def test_policy_rejects_regex_and_literal_redaction(self):
        for r in ({"id":"x","scope":"both","action":"refuse","kind":"regex","phrase":"(a+)+"},
                  {"id":"x","scope":"both","action":"redact","kind":"literal","phrase":"abc"}):
            with self.subTest(r=r),self.assertRaises(ValueError):
                m.compile_policy(json.dumps({"policy_id":"bad","rules":[r]}).encode())

    def test_bounds_and_unicode(self):
        with self.assertRaises(ValueError):m.audit(b"a"*(m.MAX+1),POL)
        with self.assertRaises(ValueError):example(chr(0xd800))
        with self.assertRaises(ValueError):m.audit(SAMPLE+b"\n",POL)

    def test_public_cli_blocks_and_redacts(self):
        p=subprocess.run([sys.executable,"prompt_privacy.py","policy.json","example.jsonl","--emit-text"],capture_output=True)
        self.assertEqual(p.returncode,1)
        self.assertEqual(json.loads(p.stdout),json.loads(Path("example-result.json").read_bytes()))
        self.assertNotIn(b"support@example.org",p.stdout)
        self.assertNotIn(b"This is an internal draft",p.stdout)

    def test_cli_invalid_data(self):
        p=subprocess.run([sys.executable,"prompt_privacy.py","policy.json","policy.json"],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertFalse(p.stdout)
