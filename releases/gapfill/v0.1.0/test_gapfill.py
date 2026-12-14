import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import gapfill as g

R=os.getenv("GAPFILL_RUNTIME")
M=os.getenv("GAPFILL_MODEL")


class Tests(unittest.TestCase):
    def test_boundaries_in_prompt(self):
        self.assertEqual(g.prompt("pre","suf"),"<|fim_prefix|>pre<|fim_suffix|>suf<|fim_middle|>")

    def test_input_reserved_markup(self):
        for x in ("<|fim_middle|>","a\0b",chr(0xd800)):
            with self.subTest(x=repr(x)),self.assertRaises(ValueError):
                g.parts({"prefix":x,"suffix":"hi","format":"text"})

    def test_length_and_formats(self):
        for x in ({"prefix":"x"*4096,"suffix":"b","format":"text"},
                  {"prefix":"a","suffix":"","format":"text"},
                  {"prefix":"a","suffix":"b","format":"shell"}):
            with self.subTest(size=len(str(x))),self.assertRaises(ValueError):
                g.parts(x)

    def test_preserve_whitespace_in_fill(self):
        self.assertEqual(g.completion(("  +\n"+g.EOS).encode()),"  +\n")

    def test_no_eos_no_candidate(self):
        with self.assertRaises(ValueError):
            g.completion(b"still generating")

    def test_disallow_unsafe_control_bytes(self):
        for x in ("\x1b","<|fim_prefix|>",""):
            with self.subTest(x=x),self.assertRaises(ValueError):
                g.completion((x+g.EOS).encode())

    def test_reject_duplicate_manifest_fields(self):
        with self.assertRaises(ValueError):
            json.loads('{"prefix":"a","prefix":"b"}',object_pairs_hook=g.unique)

    def test_reject_untrusted_decoder(self):
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/"not-runtime";x.write_bytes(b"unchosen binary")
            with self.assertRaisesRegex(ValueError,"Runtime does not match"):
                g.build(x,x,{"prefix":"a","suffix":"b","format":"text"})

    def test_new_file_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/"candidate";g.write_new(x,"one\r\ntwo")
            with self.assertRaises(FileExistsError):g.write_new(x,"changed")
            self.assertEqual(x.read_bytes(),b"one\r\ntwo")

    @unittest.skipUnless(R and M,"needs the pinned runtime and checkpoint")
    def test_real_cli_preserves_code_sides(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"candidate.py"
            out=subprocess.check_output([sys.executable,"gapfill.py","example.json","--runtime",R,"--model",M,"--max-tokens","8","--output",str(p)])
            self.assertEqual(json.loads(out),json.loads(Path("example-result.json").read_text()))
            req=json.loads(Path("example.json").read_text())
            self.assertEqual(p.read_bytes(),(req["prefix"]+"+"+req["suffix"]).encode())

    @unittest.skipUnless(R and M,"needs the pinned runtime and checkpoint")
    def test_real_plain_text_completion(self):
        out=subprocess.check_output([sys.executable,"gapfill.py","example-text.json","--runtime",R,"--model",M,"--max-tokens","12"])
        self.assertEqual(json.loads(out),json.loads(Path("example-text-result.json").read_text()))

    @unittest.skipUnless(R and M,"needs the pinned runtime and checkpoint")
    def test_real_truncated_output_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"candidate"
            r=subprocess.run([sys.executable,"gapfill.py","example-text.json","--runtime",R,"--model",M,"--max-tokens","1","--output",str(p)],capture_output=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(p.exists())
