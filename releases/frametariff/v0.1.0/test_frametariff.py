import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent
def cli(root=R,p=R/'plan.json'):
    return subprocess.run([sys.executable,'-I',str(R/'frametariff.py'),str(root),str(p)],capture_output=True,text=True)
class Tests(unittest.TestCase):
    def tweak(self,fn):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'p.json';obj=json.loads((R/'plan.json').read_text());fn(obj);p.write_text(json.dumps(obj));return cli(p=p)
    def test_independent_frame_oracle(self):
        a=json.loads(cli().stdout)
        self.assertEqual(a['verified_seconds'],dict(numerator=16003,denominator=16000))
        self.assertEqual([c['quanta'] for c in a['clips']],[1,1]);self.assertEqual(a['pooled_quanta'],2)
    def test_rounding_tradeoff(self):
        a=json.loads(self.tweak(lambda p:p.update(minimum_quanta=2)).stdout)
        self.assertEqual((a['per_clip_quanta'],a['pooled_quanta'],a['rounding_difference']),(4,2,'0.025000'))
    def test_exact_money(self):
        a=json.loads(cli().stdout);self.assertEqual((a['per_clip_cost'],a['pooled_cost']),('0.025000','0.025000'))
    def test_digest(self):
        r=self.tweak(lambda p:p['clips'][0].update(sha256='0'*64));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_traversal(self):
        r=self.tweak(lambda p:p['clips'][0].update(file='../first.wav'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_inexact_rate_refused(self):
        r=self.tweak(lambda p:p.update(rate_per_quantum=0.01));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_truncated_pcm(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);p=root/'first.wav';p.write_bytes((R/'first.wav').read_bytes()[:-1])
            obj=json.loads((R/'plan.json').read_text());obj['clips']=obj['clips'][:1];obj['clips'][0]['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
            s=root/'plan.json';s.write_text(json.dumps(obj));r=cli(root,s);self.assertEqual((r.returncode,r.stdout),(2,''))
