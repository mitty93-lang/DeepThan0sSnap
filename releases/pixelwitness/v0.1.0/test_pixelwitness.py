import json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
P=D/'swatches.png';E=D/'expectations.json'
class Tests(unittest.TestCase):
    def cli(self,p=P,e=E):
        return subprocess.run([sys.executable,'-I',str(D/'pixelwitness.py'),str(p),str(e)],capture_output=True,text=True)
    def altered(self,fn):
        with tempfile.TemporaryDirectory() as t:
            q=Path(t)/'e.json';r=json.loads(E.read_text());fn(r);q.write_text(json.dumps(r));return self.cli(e=q)
    def test_exact_whole(self):
        r=self.cli();self.assertEqual(r.returncode,0,r.stderr)
        x=json.loads(r.stdout)['regions'][0]
        self.assertEqual(x['fully_transparent'],3);self.assertEqual(x['unlisted'],0)
        self.assertEqual({a['rgba']:(a['actual'],a['first']) for a in x['colors']},{'#FF0000FF':(5,[0,0]),'#00FF0080':(4,[1,0]),'#81330200':(3,[2,0])})
    def test_region_independence(self):
        x=json.loads(self.cli().stdout)['regions'][1]
        self.assertEqual(x['pixels'],4);self.assertEqual(x['fully_transparent'],1)
    def test_counts_fail(self):
        r=self.altered(lambda q:q['regions'][0]['expected'].__setitem__('#FF0000FF',4))
        self.assertEqual(r.returncode,1);self.assertFalse(json.loads(r.stdout)['passed'])
    def test_bounds(self):
        r=self.altered(lambda q:q['regions'][0].__setitem__('box',[0,0,5,3]));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_checksum(self):
        r=self.altered(lambda q:q.__setitem__('source_sha256','0'*64));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_color_alias(self):
        r=self.altered(lambda q:q['regions'][0]['expected'].__setitem__('#ff0000ff',0));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_invalid_png(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.png';p.write_bytes(P.read_bytes()[:18]);q=Path(t)/'e.json'
            import hashlib
            d=json.loads(E.read_text());d['source_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();q.write_text(json.dumps(d))
            r=self.cli(p,q);self.assertEqual((r.returncode,r.stdout),(2,''))
