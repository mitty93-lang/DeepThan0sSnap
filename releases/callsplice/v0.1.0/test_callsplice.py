import hashlib,json
from pathlib import Path
import subprocess,sys,tempfile,unittest
R=Path(__file__).resolve().parent
F=R/'example.sse'
class Test(unittest.TestCase):
    def cli(self,*args,src=F):
        return subprocess.run([sys.executable,'-I',str(R/'callsplice.py'),str(src),*args],capture_output=True,text=True)
    def altered(self,callback):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/'input.sse';q.write_bytes(callback(F.read_bytes()));return self.cli('--include-arguments',src=q)
    def test_actual_order_and_payload(self):
        r=self.cli('--include-arguments');self.assertEqual(r.returncode,0,r.stderr)
        rows=json.loads(r.stdout)['calls']
        self.assertEqual([(x['name'],x['arguments']) for x in rows],[('room_hours',{'room':'studio'}),('weekday',{'day':4})])
        self.assertEqual(rows[0]['argument_sha256'],hashlib.sha256(b'{"room":"studio"}').hexdigest())
    def test_default_nondisclosure(self):
        r=self.cli();self.assertEqual(r.returncode,0);self.assertNotIn('"arguments"',r.stdout);self.assertNotIn('studio',r.stdout)
    def test_truncated(self):
        r=self.altered(lambda b:b.split(b'data: [DONE]')[0]);self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_mixed_identity(self):
        r=self.altered(lambda b:b.replace(b'"id":"demo"',b'"id":"other"',1));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_bad_json_arguments(self):
        r=self.altered(lambda b:b.replace(b'4}',b'4'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_duplicate_arguments_keys(self):
        def tamper(b):
            return b.replace(b'4}', b'4,'+bytes([92])+b'"day'+bytes([92])+b'":5}')
        r=self.altered(tamper);self.assertEqual((r.returncode,r.stdout),(2,''));self.assertIn('duplicate JSON key',r.stderr)
    def test_after_done(self):
        r=self.altered(lambda b:b+b'data: {}\n\n');self.assertEqual((r.returncode,r.stdout),(2,''))
