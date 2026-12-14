import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from fixture import create
from modelintake import preflight,verify
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.p=Path(self.t.name)/"example";create(self.p)
        (self.p/"config.json").write_text('{"architectures":["Qwen2ForCausalLM"]}')
        self.e=Path("architecture.json")
    def test_real_binary_inventory(self):
        a=preflight(self.p,self.e)
        self.assertEqual((a["ready_for_handoff"],a["tensors"],a["payload_bytes"]),(True,3,10))
    def test_match_then_payload_drift(self):
        lock=preflight(self.p,self.e)["candidate_lock"]
        f=self.p.parent/"approved.json";f.write_text(json.dumps(lock))
        self.assertTrue(verify(self.p,self.e,f)["ready_for_handoff"])
        b=self.p/"a.safetensors";x=b.read_bytes();b.write_bytes(x[:-1]+bytes([x[-1]^1]))
        o=verify(self.p,self.e,f)
        self.assertEqual((o["ready_for_handoff"],o["lock_mismatches"]),(False,["a.safetensors"]))
    def test_extra_file(self):
        (self.p/"extra.safetensors").write_bytes(b"test")
        with self.assertRaises(ValueError):preflight(self.p,self.e)
    def test_large_unexpected_flags(self):
        (self.p/"config.json").write_text('{"architectures":["Qwen2ForCausalLM"],"auto_map":{"x":"foo"},"quantization_config":{"bits":2}}')
        self.assertEqual(preflight(self.p,self.e)["reasons"],["custom_code_declared","quantization_review_needed"])
    def test_bad_index(self):
        f=self.p/"index.json";x=json.loads(f.read_text());x["metadata"]["total_size"]=20;f.write_text(json.dumps(x))
        self.assertEqual(preflight(self.p,self.e)["reasons"],["index_disagrees_with_tensor_structure"])
    def test_cli(self):
        p=subprocess.run([sys.executable,"modelintake.py","lock",str(self.p),str(self.e)],check=True,capture_output=True,text=True)
        f=self.p.parent/"locked.json";f.write_text(p.stdout)
        t=subprocess.run([sys.executable,"modelintake.py","verify",str(self.p),str(self.e),"--expected-lock",str(f)],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(t.stdout)["lock_mismatches"],[])
