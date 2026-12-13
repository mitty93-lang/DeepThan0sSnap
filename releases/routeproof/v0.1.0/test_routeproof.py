import json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from routeproof import plan,unique
R=Path(__file__).resolve().parent
def fixture():return json.loads((R/'example.json').read_text())
class Tests(unittest.TestCase):
    def test_three_filter_reasons(self):
        a=plan(fixture())
        self.assertEqual([x['status'] for x in a['candidates']],['missing_parameters','eligible','excluded','no_snapshot_row','eligible'])
        self.assertEqual(a['request_fragment']['provider']['only'],['beta/fast','epsilon'])
    def test_no_match_no_request(self):
        d=fixture();d['candidates']=[]
        self.assertIsNone(plan(d)['request_fragment'])
    def test_fallback_setting(self):
        d=fixture();d['policy']['prohibit_fallback']=False
        p=plan(d)['request_fragment']['provider']
        self.assertTrue(p['allow_fallbacks']);self.assertEqual(p['only'],p['order'])
    def test_case_and_explicit_list(self):
        d=fixture();d['policy']['priority']=['beta'];self.assertIsNone(plan(d)['request_fragment'])
        d['policy']['priority']=['Beta']
        with self.assertRaises(ValueError):plan(d)
    def test_malformed(self):
        for v in (1,'false',None):
            d=fixture();d['policy']['prohibit_fallback']=v
            with self.assertRaises(ValueError):plan(d)
        d=fixture();d['candidates'].extend(d['candidates'][:1])
        with self.assertRaises(ValueError):plan(d)
        with self.assertRaises(ValueError):json.loads('{"model":1,"model":2}',object_pairs_hook=unique)
    def test_cli_level(self):
        cmd=[sys.executable,str(R/'routeproof.py')]
        a=subprocess.run(cmd+[str(R/'example.json')],check=True,capture_output=True)
        self.assertEqual(a.stdout,(R/'EXPECTED.json').read_bytes())
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'x.json';d=fixture();d['candidates']=[];f.write_text(json.dumps(d))
            a=subprocess.run(cmd+[str(f)],capture_output=True)
            self.assertEqual((a.returncode,json.loads(a.stdout)['request_fragment']),(1,None))
            f.write_text('{}');a=subprocess.run(cmd+[str(f)],capture_output=True)
            self.assertEqual((a.returncode,a.stdout),(2,b''))
