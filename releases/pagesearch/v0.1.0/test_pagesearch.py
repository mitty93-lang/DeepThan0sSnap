import json,math
from pathlib import Path
import subprocess,sys,tempfile,unittest
R=Path(__file__).resolve().parent
class Test(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,'-I',str(R/'pagesearch.py'),*map(str,args)],capture_output=True,text=True)
    def idx(self):
        return self.cli('index',R,'garden.html','barrel.html','bed.html')
    def query(self,q,*args):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'index';p.write_text(self.idx().stdout)
            return self.cli('search',p,q,*args)
    def test_bm25_oracle(self):
        rows=json.loads(self.query('garden').stdout)['results']
        self.assertEqual([r['page'] for r in rows],['garden.html','bed.html'])
        # Three documents with lengths 7, 9 and 10; garden occurs 3x in length 7.
        expected=math.log(1+(3-2+.5)/(2+.5))*6.6/(3+1.2*(.25+.75*7/(26/3)))
        self.assertAlmostEqual(rows[0]['score'],expected)
    def test_hidden(self):
        d={x['page']:x['body'] for x in json.loads(self.idx().stdout)['pages']}
        self.assertEqual(d['garden.html'],'Rain Garden garden garden. Mulch holds water.')
        self.assertNotIn('archive-link',d['bed.html'])
    def test_excerpt_and_cap(self):
        r=json.loads(self.query('rain','--limit','1').stdout)['results']
        self.assertEqual(len(r),1);self.assertIn('Rain',r[0]['excerpt'])
    def test_no_match(self):
        self.assertEqual(json.loads(self.query('secret').stdout)['results'],[])
    def test_duplicate(self):
        r=self.cli('index',R,'bed.html','bed.html');self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_path_outside(self):
        with tempfile.TemporaryDirectory() as d:
            r=self.cli('index',d,R/'bed.html');self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_bad_query(self):
        r=self.query('...');self.assertEqual((r.returncode,r.stdout),(2,''))
