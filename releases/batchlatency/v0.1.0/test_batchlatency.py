import json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
def cli(after=D/'after.json',*args):
    return subprocess.run([sys.executable,'-I',str(D/'batchlatency.py'),str(D/'before.json'),str(after),*args],capture_output=True,text=True)
class Tests(unittest.TestCase):
    def alter(self,fn):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.json';x=json.loads((D/'after.json').read_bytes());fn(x);p.write_text(json.dumps(x));return cli(p)
    def test_independent_oracle(self):
        r=cli();self.assertEqual(r.returncode,0)
        x=json.loads(r.stdout)
        p=x['measures']
        self.assertEqual(x['inter_token_samples'],8)
        self.assertEqual((p['first_token_p50_us']['before'],p['first_token_p95_us']['before'],p['inter_token_p95_us']['before']),(2000,4000,250))
        self.assertEqual((p['first_token_p95_us']['after'],p['inter_token_p95_us']['after']),(3500,200))
    def test_hidden_tail_regression(self):
        r=cli(D/'tail.json');self.assertEqual(r.returncode,1)
        p=json.loads(r.stdout)['measures'];self.assertEqual(p['first_token_p95_us']['after'],4600);self.assertFalse(p['inter_token_p95_us']['passed'])
    def test_explicit_threshold(self):
        self.assertEqual(cli(D/'tail.json','--max-tail-increase','60').returncode,0)
        self.assertEqual(cli(D/'tail.json','--max-tail-increase','59').returncode,1)
    def test_token_workloads_mismatch(self):
        r=self.alter(lambda x:x[0].update(input_tokens=99));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_missing_request(self):
        r=self.alter(lambda x:x.pop());self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_bad_inter_token_length(self):
        r=self.alter(lambda x:x[0].update(itl_us=[200]));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_duplicate_fixture_id(self):
        r=self.alter(lambda x:x[1].update(id='fixture-1'));self.assertEqual((r.returncode,r.stdout),(2,''))
