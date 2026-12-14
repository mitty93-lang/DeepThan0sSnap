import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import prompt_recipe as p

FIX=json.loads(Path("reference-cases.json").read_text())
TOK=os.getenv("RECIPECHECK_TOKENIZER")


class RecipeTests(unittest.TestCase):
    def test_reference_prompts(self):
        for x in FIX:
            self.assertEqual(p.render(x["messages"]),x["prompt"])

    def test_assistant_history_has_one_eos(self):
        self.assertEqual(p.render(FIX[0]["messages"]).count(p.EOS),1)

    def test_required_user_ending(self):
        with self.assertRaises(ValueError):
            p.render(FIX[0]["messages"][:-1])

    def test_refuses_special_markup_in_content(self):
        for x in (p.BOS,p.ASSIST,"<think>","<image>","｜DSML｜"):
            with self.subTest(x=x),self.assertRaises(ValueError):
                p.render([{"role":"user","content":"Before "+x}])

    def test_control_fields_rejected(self):
        with self.assertRaises(ValueError):
            p.render([{"role":"user","content":"Hello","tool_calls":[]}])

    def test_order_and_empty(self):
        for messages in ([{"role":"assistant","content":"hi"}],[],[{"role":"user","content":" "}]):
            with self.subTest(messages=messages),self.assertRaises(ValueError):
                p.render(messages)

    def test_decode(self):
        msg=p.parse("completion.json")
        self.assertEqual(p.decode(msg)["finish_reason"],"stop")
        self.assertNotIn(p.EOS,p.decode(msg)["content"])

    def test_decode_requires_plain_completed_text(self):
        for s in ("no ending","<think>secret"+p.EOS,"hello"+p.EOS+p.EOS):
            with self.subTest(s=s),self.assertRaises(ValueError):
                p.decode(s)

    def test_cli_decode(self):
        out=subprocess.check_output([sys.executable,"prompt_recipe.py","decode","completion.json"])
        self.assertEqual(json.loads(out),p.decode(p.parse("completion.json")))

    @unittest.skipUnless(TOK,"set RECIPECHECK_TOKENIZER to the pinned artifact")
    def test_token_ids_match_four_reference_cases(self):
        for x in FIX:
            out=p.encode(TOK,x["messages"],256,32,True)
            self.assertEqual(out["token_ids"],x["token_ids"])

    @unittest.skipUnless(TOK,"set RECIPECHECK_TOKENIZER to the pinned artifact")
    def test_exact_budget_boundary(self):
        x=FIX[0]
        length=len(x["token_ids"])
        self.assertTrue(p.encode(TOK,x["messages"],length+1,1)["fits"])
        self.assertEqual(p.encode(TOK,x["messages"],length,1)["excess_tokens"],1)

    @unittest.skipUnless(TOK,"set RECIPECHECK_TOKENIZER to the pinned artifact")
    def test_wrong_checksum_fails(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"tokenizer.json";path.write_text("{}")
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                p.encode(path,FIX[0]["messages"],256,32)

    @unittest.skipUnless(TOK,"set RECIPECHECK_TOKENIZER to the pinned artifact")
    def test_cli_budget(self):
        cmd=[sys.executable,"prompt_recipe.py","encode",TOK,"messages.json","--output-tokens","32","--context-tokens"]
        out=subprocess.check_output([*cmd,"256"])
        self.assertEqual(json.loads(out),p.parse("example-result.json"))
        r=subprocess.run([*cmd,"35"],capture_output=True)
        self.assertEqual(r.returncode,1)
        self.assertFalse(json.loads(r.stdout)["fits"])
