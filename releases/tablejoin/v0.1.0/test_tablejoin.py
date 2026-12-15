import csv,hashlib,io,json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent
def run(*args,root=R,plan=R/'manifest.json'):
    return subprocess.run([sys.executable,'-I',str(R/'tablejoin.py'),str(root),str(plan),*args],capture_output=True)
class Test(unittest.TestCase):
    def mutation(self,text):
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); p=r/'first.csv';p.write_bytes((R/'first.csv').read_bytes());q=r/'second.csv';q.write_text(text)
            m=json.loads((R/'manifest.json').read_bytes());m['pages'][1]['sha256']=hashlib.sha256(q.read_bytes()).hexdigest()
            f=r/'m';f.write_text(json.dumps(m));return run(root=r,plan=f)
    def edit_spec(self,cb):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'plan';m=json.loads((R/'manifest.json').read_bytes());cb(m);f.write_text(json.dumps(m));return run(plan=f)
    def test_actual_table(self):
        r=run();self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(list(csv.reader(io.StringIO(r.stdout.decode(),newline=''))),[['ref','room','observation'],['A01','West','Shelf checked\nSecond line'],['A02','East','Label verified'],['A03','Annex','Printed, legible']])
    def test_precise_multiline_provenance(self):
        r=run('--receipt');self.assertEqual(r.returncode,0,r.stderr)
        g=json.loads(r.stdout)['provenance']
        self.assertEqual([(x['page'],x['source_lines']) for x in g],[('first.csv',[2,3]),('first.csv',[4,4]),('second.csv',[2,2])])
    def test_header_drift(self):
        r=self.mutation('ref,room,notes\nA03,Annex,text\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_duplicate_key(self):
        r=self.mutation('ref,room,observation\nA01,Annex,text\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_corrupt_csv(self):
        r=self.mutation('ref,room,observation\nA03,Annex,"unfinished\n');self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_pin(self):
        r=self.edit_spec(lambda m:m['pages'][1].update(sha256='0'*64));self.assertEqual((r.returncode,r.stdout),(2,b''))
    def test_path(self):
        r=self.edit_spec(lambda m:m['pages'][0].update(file='../first.csv'));self.assertEqual((r.returncode,r.stdout),(2,b''))
