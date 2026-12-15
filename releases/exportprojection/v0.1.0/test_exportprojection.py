import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
def cli(*args,source=D/'records.jsonl',plan=D/'plan.json'):
    return subprocess.run([sys.executable,'-I',str(D/'exportprojection.py'),str(source),str(plan),*args],capture_output=True)
class Tests(unittest.TestCase):
    def test_exact_records(self):
        r=cli();self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual([json.loads(v) for v in r.stdout.splitlines()],[dict(label='Café visit',count=4,usage=True),dict(label='Study room',count=0)])
        self.assertNotIn(b'private',r.stdout)
    def test_receipt(self):
        r=json.loads(cli('--receipt').stdout)
        self.assertEqual((r['accepted'],r['withheld']),(2,1))
        self.assertEqual(r['issues'],[dict(line=3,issues=[dict(field='label',reason='missing')])])
        self.assertEqual(r['projected_sha256'],hashlib.sha256(cli().stdout).hexdigest())
    def test_gate(self):
        r=cli('--require-all');self.assertEqual((r.returncode,r.stdout),(1,b''))
    def change(self,raw=None,fn=lambda x:None):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);s=p/'records';q=p/'plan'
            data=(D/'records.jsonl').read_bytes() if raw is None else raw
            s.write_bytes(data); plan=json.loads((D/'plan.json').read_bytes());plan['source_sha256']=hashlib.sha256(data).hexdigest()
            fn(plan);q.write_text(json.dumps(plan));return cli('--receipt',source=s,plan=q)
    def test_bad_pin(self):
        r=self.change(fn=lambda p:p.update(source_sha256='0'*64));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_subtree_refused(self):
        r=self.change(fn=lambda p:p['fields'][0].update(pointer='/conversation'))
        x=json.loads(r.stdout);self.assertEqual(x['accepted'],0);self.assertEqual(x['withheld'],3)
    def test_duplicate_key(self):
        r=self.change(b'{"x":1,"x":2}\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bad_pointer_escape(self):
        r=self.change(fn=lambda p:p['fields'][0].update(pointer='/name~2bad'));self.assertEqual((r.returncode,r.stdout),(2,b''))
