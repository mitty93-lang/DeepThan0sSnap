import hashlib,json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from zipfile import ZipFile
R=Path(__file__).resolve().parent
class Test(unittest.TestCase):
    def setup_case(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);return Path(td.name)
    def cli(self,*arguments):
        return subprocess.run([sys.executable,'-I',str(R/'docenvelope.py'),*map(str,arguments)],capture_output=True,text=True)
    def create(self,p,spec=R/'example.json',root=R/'documents'):
        return self.cli('create',root,spec,p)
    def test_exact(self):
        q=self.setup_case()/'a.zip';self.assertEqual(self.create(q).returncode,0)
        r=self.cli('verify',q);self.assertEqual(r.returncode,0)
        rows=json.loads(r.stdout)['documents']
        b=b'room,opens\nwest,09:00\neast,10:15\n'
        self.assertEqual(rows[0],dict(path='hours.csv',bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
        with ZipFile(q) as z:
            self.assertEqual(z.namelist(),['ENVELOPE.json','documents/hours.csv','documents/orientation.md'])
    def test_order_independence(self):
        p=self.setup_case();s=p/'spec';s.write_text('["hours.csv","orientation.md"]')
        self.assertEqual(self.create(p/'a').returncode,0);self.assertEqual(self.create(p/'b',s).returncode,0)
        self.assertEqual((p/'a').read_bytes(),(p/'b').read_bytes())
    def test_traversal(self):
        p=self.setup_case();s=p/'spec';s.write_text('["../example.json"]')
        r=self.create(p/'a',s);self.assertEqual((r.returncode,r.stdout,(p/'a').exists()),(2,'',False))
    def test_symlink(self):
        p=self.setup_case();s=p/'spec';s.write_text('["alias.txt"]')
        (p/'alias.txt').symlink_to(R/'documents'/'excluded.txt')
        r=self.create(p/'a',s,p);self.assertEqual((r.returncode,(p/'a').exists()),(2,False))
    def test_tamper(self):
        p=self.setup_case();self.assertEqual(self.create(p/'a').returncode,0)
        with ZipFile(p/'a') as origin,ZipFile(p/'b','w') as target:
            for n in origin.namelist():
                target.writestr(n,b'tampered' if n=='documents/hours.csv' else origin.read(n))
        r=self.cli('verify',p/'b');self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_no_overwrite(self):
        q=self.setup_case()/'a';q.write_bytes(b'before')
        self.assertEqual(self.create(q).returncode,2);self.assertEqual(q.read_bytes(),b'before')
    def test_case_conflict(self):
        p=self.setup_case();s=p/'spec';s.write_text('["a/review.md","A/journal.md"]')
        r=self.create(p/'a',s,p);self.assertIn('case-insensitive',r.stderr);self.assertFalse((p/'a').exists())
