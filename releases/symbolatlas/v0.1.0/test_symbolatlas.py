import json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
def cli(*args):return subprocess.run([sys.executable,'-I',str(D/'symbolatlas.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def tmp(self):
        z=tempfile.TemporaryDirectory();self.addCleanup(z.cleanup);return Path(z.name)
    def index(self,root=D):return cli('index',root,'example.py')
    def atlas(self):
        p=self.tmp()/'atlas';p.write_bytes(self.index().stdout);return p
    def test_real_static_index(self):
        r=self.index();self.assertEqual(r.returncode,0,r.stderr)
        s=json.loads(r.stdout)['sources'][0]['symbols']
        self.assertEqual([v['qualified_name'] for v in s],['Library','Library.hours','Library.room','Library.room.label','repeat','repeat'])
        self.assertEqual(s[2]['kind'],'async_function')
    def test_exact_decorated_bytes(self):
        r=cli('excerpt',D,self.atlas(),'example.py:Library.hours@5')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,b'    @staticmethod\n    def hours():\n        return "09:00"\n')
    def test_nested_unicode(self):
        r=cli('excerpt',D,self.atlas(),'example.py:Library.room.label@10')
        self.assertIn('Café'.encode(),r.stdout)
    def test_changed_source(self):
        d=self.tmp();(d/'example.py').write_bytes((D/'example.py').read_bytes()+b'\n')
        r=cli('excerpt',d,self.atlas(),'example.py:Library.hours@5');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_tampered_span(self):
        p=self.atlas();x=json.loads(p.read_bytes());x['sources'][0]['symbols'][1]['end']=9;p.write_text(json.dumps(x))
        r=cli('excerpt',D,p,'example.py:Library.hours@5');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_syntax_error(self):
        d=self.tmp();(d/'example.py').write_text('def invalid(:')
        r=self.index(d);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_outside_path(self):
        r=cli('index',D,'../example.py');self.assertEqual((r.returncode,r.stdout),(2,b''))
