import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
def command(*a):return subprocess.run([sys.executable,'-I',str(D/'spanunion.py'),*map(str,a)],capture_output=True)
class Tests(unittest.TestCase):
    def work(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);return Path(t.name)
    def fixture(self):
        return command('pack',D,D/'requests.json')
    def test_union(self):
        r=self.fixture();self.assertEqual(r.returncode,0,r.stderr);o=json.loads(r.stdout)
        self.assertEqual(len(o['blocks']),1);self.assertEqual(o['stored_context_bytes'],45)
        self.assertEqual(o['requested_bytes'],87);self.assertEqual(o['saved_context_bytes'],42)
    def test_exact_with_accent(self):
        p=self.work()/'bundle';p.write_bytes(self.fixture().stdout)
        r=command('recover',p,'west');self.assertEqual(r.returncode,0)
        self.assertEqual(r.stdout,'West café. Read the route'.encode('utf-8')+b' ')
    def test_each_descriptor_roundtrip(self):
        p=self.work()/'bundle';p.write_bytes(self.fixture().stdout)
        source=(D/'notes.txt').read_bytes()
        for row in json.loads((D/'requests.json').read_bytes()):
            result=command('recover',p,row['id']);self.assertEqual(result.stdout,source[row['start']:row['end']])
    def mutate(self,update):
        rs=json.loads((D/'requests.json').read_bytes());update(rs)
        p=self.work()/'r.json';p.write_text(json.dumps(rs));return command('pack',D,p)
    def test_digest(self):
        r=self.mutate(lambda rs:rs[0].update(sha256='0'*64));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_split_codepoint(self):
        r=self.mutate(lambda rs:rs[0].update(end=9));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_path(self):
        r=self.mutate(lambda rs:rs[0].update(source='../notes.txt'));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bundle_changed(self):
        data=json.loads(self.fixture().stdout);data['blocks'][0]['text']='changed';p=self.work()/'b';p.write_text(json.dumps(data))
        r=command('recover',p,'west');self.assertEqual((r.returncode,r.stdout),(2,b''))
