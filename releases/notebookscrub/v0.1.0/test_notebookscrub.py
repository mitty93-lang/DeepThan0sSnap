import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
F=D/'example.ipynb'
class Tests(unittest.TestCase):
    def tmp(self):
        x=tempfile.TemporaryDirectory();self.addCleanup(x.cleanup);return Path(x.name)
    def cli(self,out,source=F):
        return subprocess.run([sys.executable,'-I',str(D/'notebookscrub.py'),str(source),str(out)],capture_output=True,text=True)
    def test_exact_preservation(self):
        out=self.tmp()/'copy';r=self.cli(out);self.assertEqual(r.returncode,0,r.stderr)
        a=json.loads(F.read_bytes());b=json.loads(out.read_bytes())
        self.assertEqual([(x['id'],x['source']) for x in a['cells']],[(x['id'],x['source']) for x in b['cells']])
        self.assertEqual(b['cells'][1]['outputs'],[]);self.assertEqual(b['cells'][1]['execution_count'],None)
        self.assertEqual(b['metadata'],{});self.assertNotIn('attachments',b['cells'][0])
    def test_receipt(self):
        out=self.tmp()/'copy';x=json.loads(self.cli(out).stdout)
        self.assertEqual((x['cells_retained'],x['output_records_removed'],x['attachments_removed'],x['execution_counts_cleared']),(3,1,1,1))
        self.assertEqual(x['output_sha256'],hashlib.sha256(out.read_bytes()).hexdigest())
    def test_idempotent(self):
        d=self.tmp();a=d/'a';b=d/'b';self.assertEqual(self.cli(a).returncode,0);self.assertEqual(self.cli(b,a).returncode,0);self.assertEqual(a.read_bytes(),b.read_bytes())
    def test_no_overwrite(self):
        out=self.tmp()/'copy';out.write_text('previous review');r=self.cli(out);self.assertEqual((r.returncode,r.stdout,out.read_text()),(2,'','previous review'))
    def tweak(self,fn):
        d=self.tmp();p=d/'in';out=d/'out';data=json.loads(F.read_bytes());fn(data);p.write_text(json.dumps(data));return self.cli(out,p),out
    def test_unresolved_attachment(self):
        r,out=self.tweak(lambda n:n['cells'][0].update(source='![diagram](attachment:test.png)'))
        self.assertEqual((r.returncode,r.stdout,out.exists()),(2,'',False))
    def test_repeated_id(self):
        r,out=self.tweak(lambda n:n['cells'][1].update(id='intro'));self.assertEqual((r.returncode,out.exists()),(2,False))
    def test_unknown_fields(self):
        r,out=self.tweak(lambda n:n['cells'][1].update(original_output='hidden'));self.assertEqual((r.returncode,out.exists()),(2,False))
