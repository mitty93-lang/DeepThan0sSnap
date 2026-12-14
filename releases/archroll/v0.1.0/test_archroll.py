import json
from pathlib import Path
import subprocess
import sys
import unittest
from archroll import compare,digest
P=Path(__file__).parent
def b(n):return (P/n).read_bytes()
def js(x):return json.dumps(x).encode()
class Review(unittest.TestCase):
    def setUp(self):
        self.before=b("evidence.json");self.after=b("candidate-partial.json")
        self.cfg={n:b(n+".json") for n in ("text","quant")};self.p=json.loads(b("policy.json"))
    def do(self):return compare(js(self.p),self.before,self.after,self.cfg)
    def test_two_independent_holds(self):
        r=self.do();q,t=r["models"]
        self.assertFalse(r["ready"]);self.assertEqual(q["holds"],["special_configuration_requires_review"])
        self.assertEqual(t["lost"],["Qwen2ForCausalLM"])
        self.assertFalse(t["candidate_supports"]);self.assertTrue(t["previously_supported"])
    def test_approved_same_snapshot_pass(self):
        self.after=self.before;self.p["candidate_sha256"]=digest(self.after)
        self.p["models"]["quant"]["permit_review_flags"]=True
        self.assertTrue(self.do()["ready"])
    def test_bad_pin(self):
        self.after+=b" "
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):self.do()
    def test_absent_requirement_invalid(self):
        self.p["models"]["text"]["required_architecture"]="OtherModel"
        with self.assertRaisesRegex(ValueError,"explicitly named"):self.do()
    def test_exact_models_required(self):
        self.cfg.pop("quant")
        with self.assertRaisesRegex(ValueError,"match all"):self.do()
    def test_required_class_is_not_any_match(self):
        cfg=js({"architectures":["Qwen2ForCausalLM","LlamaForCausalLM"]})
        self.cfg["text"]=cfg;self.p["models"]["text"]["sha256"]=digest(cfg)
        r=self.do()["models"][1]
        self.assertEqual(r["candidate_evidence"],["LlamaForCausalLM"]);self.assertFalse(r["candidate_supports"])
    def test_real_cli(self):
        r=subprocess.run([sys.executable,"-B","archroll.py","policy.json","evidence.json","candidate-partial.json","--config","text=text.json","--config","quant=quant.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,1,r.stderr);self.assertFalse(json.loads(r.stdout)["ready"])
