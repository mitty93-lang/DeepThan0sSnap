import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent
F=R/'swatch.png';S=R/'plan.json'
class Tests(unittest.TestCase):
    def tmp(self):
        z=tempfile.TemporaryDirectory();self.addCleanup(z.cleanup);return Path(z.name)
    def call(self,o,s=S,f=F):
        return subprocess.run([sys.executable,'-I',str(R/'opaquepatch.py'),str(f),str(s),str(o)],capture_output=True)
    def test_independent_pixels(self):
        before=F.read_bytes();o=self.tmp()/'a.png';r=self.call(o);self.assertEqual(r.returncode,0,r.stderr)
        wanted={(1,0),(2,0),(1,1),(2,1),(3,1),(2,2),(3,2)}
        with Image.open(o) as result:
            self.assertEqual(result.size,(4,3));self.assertEqual(result.info,{})
            for y in range(3):
                for x in range(4):
                    target=(17,34,51,255) if (x,y) in wanted else (x*40,y*60,255-(x+y)*30,0 if x==2 else 255)
                    self.assertEqual(result.getpixel((x,y)),target)
        self.assertEqual(before,F.read_bytes())
    def test_receipt(self):
        p=self.tmp()/'o';r=json.loads(self.call(p).stdout)
        self.assertEqual((r['covered_pixels'],r['outside_pixels_preserved']),(7,5))
        self.assertEqual(r['output_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
    def mutate(self,fn):
        d=self.tmp();q=d/'plan';p=d/'out';s=json.loads(S.read_text());fn(s);q.write_text(json.dumps(s));return self.call(p,q),p
    def test_outside(self):
        r,p=self.mutate(lambda s:s.update(boxes=[[0,0,5,3]]));self.assertEqual((r.returncode,r.stdout,p.exists()),(2,b'',False))
    def test_opaque_required(self):
        r,p=self.mutate(lambda s:s.update(color='#11223300'));self.assertEqual((r.returncode,p.exists()),(2,False))
    def test_wrong_pin(self):
        r,p=self.mutate(lambda s:s.update(source_sha256='0'*64));self.assertEqual((r.returncode,p.exists()),(2,False))
    def test_existing_destination(self):
        p=self.tmp()/'out';p.write_bytes(b'previous');r=self.call(p);self.assertEqual((r.returncode,p.read_bytes()),(2,b'previous'))
    def test_deterministic_image(self):
        d=self.tmp();a=d/'a';b=d/'b';self.assertEqual(self.call(a).returncode,0);self.assertEqual(self.call(b).returncode,0);self.assertEqual(a.read_bytes(),b.read_bytes())
