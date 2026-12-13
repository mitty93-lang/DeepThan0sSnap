import json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from archmatch import evaluate
R=Path(__file__).resolve().parent
E=(R/'evidence.json').read_bytes()
def enc(d):return json.dumps(d).encode()
class Tests(unittest.TestCase):
    def test_exact_known_evidence(self):
        a=evaluate((R/'example.json').read_bytes(),E)
        self.assertEqual(a['decision'],'native_architecture_evidence_found')
        self.assertTrue(a['architectures'][0]['native_evidence_url'].endswith('/v0.5.9/python/sglang/srt/models/qwen2.py'))
        self.assertIsNone(a['architectures'][1]['native_evidence_url'])
        self.assertNotIn('demo.LocalReference',json.dumps(a))
    def test_multiple_declarations(self):
        a=evaluate(enc({'architectures':['Phi3ForCausalLM','LlamaForCausalLM']}),E)
        self.assertEqual(a['decision'],'multiple_declarations_match')
    def test_exact_case_only(self):
        self.assertEqual(evaluate(enc({'architectures':['qwen2ForCausalLM']}),E)['decision'],'no_match_in_supplied_evidence')
    def test_conflict_and_invalid_filename(self):
        d=json.loads(E);d['modules']['new.py']=['Qwen2ForCausalLM']
        with self.assertRaisesRegex(ValueError,'conflicting'):evaluate(enc({'architectures':['A']}),enc(d))
        d=json.loads(E);d['modules']['../m.py']=['A']
        with self.assertRaisesRegex(ValueError,'filename'):evaluate(enc({'architectures':['A']}),enc(d))
    def test_bad_inputs(self):
        for c in (b'{}',b'{"architectures":[]}',b'{"architectures":["A","A"]}',b'{"architectures":[3]}',b'{"architectures":1,"architectures":2}'):
            with self.assertRaises(ValueError):evaluate(c,E)
    def test_cli_native_no_match_and_bad(self):
        cmd=[sys.executable,str(R/'archmatch.py')]
        r=subprocess.run(cmd+[str(R/'example.json'),str(R/'evidence.json')],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(0,(R/'EXPECTED.json').read_bytes()))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'model.json';p.write_bytes(enc({'architectures':['Other']}))
            r=subprocess.run(cmd+[str(p),str(R/'evidence.json')],capture_output=True)
            self.assertEqual(r.returncode,1)
            self.assertEqual(json.loads(r.stdout)['decision'],'no_match_in_supplied_evidence')
            p.write_text('{}')
            r=subprocess.run(cmd+[str(p),str(R/'evidence.json')],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''))
