import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent
def cli(root=R,roster=R/'roster.json'):
    return subprocess.run([sys.executable,'-I',str(R/'cardbridge.py'),str(root),str(roster)],capture_output=True)
class Tests(unittest.TestCase):
    def test_exact_pinned_registry(self):
        r=cli();self.assertEqual(r.returncode,0,r.stderr);a,b=json.loads(r.stdout)['records']
        self.assertEqual(a['missing_discovery_fields'],['license','pipeline_tag']);self.assertEqual(a['declared'],{})
        self.assertEqual(b['declared']['license'],'mit');self.assertEqual(b['declared']['language'],['en','fr'])
        self.assertEqual(b['sha256'],hashlib.sha256((R/'caption-card.md').read_bytes()).hexdigest())
        self.assertEqual(b['ignored_field_count'],1)
    def case(self,text,changed=False):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);m=p/'a.md';m.write_text(text);q=p/'roster.json'
            q.write_text(json.dumps([dict(id='trial/x',file=m.name,sha256='0'*64 if changed else hashlib.sha256(m.read_bytes()).hexdigest())]))
            return cli(p,q)
    def test_duplicate_key(self):
        r=self.case('---\nlicense: mit\nlicense: cc0\n---\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_alias(self):
        r=self.case('---\nlicense: &x mit\ntags: [*x]\n---\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_explicit_tag(self):
        r=self.case('---\nlicense: !!str mit\n---\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bad_license_structure(self):
        r=self.case('---\nlicense: [mit, cc0]\n---\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_bad_pin(self):
        r=self.case('no header',changed=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_unknown_fields_no_values(self):
        r=self.case('---\ntags: docs\nignore-this: literal_example\n---\n')
        self.assertEqual(r.returncode,0);self.assertNotIn(b'literal_example',r.stdout)
