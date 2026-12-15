import subprocess,sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
R=Path(__file__).resolve().parent
F=R/'library.epub'
class Test(unittest.TestCase):
    def cli(self,p=F,*args):
        return subprocess.run([sys.executable,'-I',str(R/'bookspine.py'),str(p),*args],capture_output=True,text=True)
    def change(self,part,fn,*args):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.epub'
            with ZipFile(F) as src,ZipFile(p,'w') as out:
                for n in src.namelist():
                    data=src.read(n);out.writestr(n,fn(data) if n==part else data)
            return self.cli(p,*args)
    def test_exact_reading_copy(self):
        r=self.cli();self.assertEqual(r.returncode,0)
        self.assertEqual(r.stdout,'Chapter 1: West\n\nWest\nPlan the west visit.\n\nChapter 2: East\n\nEast\nCafé & reading.\n')
    def test_missing_input(self):
        r=self.cli(R/'absent.epub');self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_outside_path(self):
        r=self.change('OPS/main.opf',lambda b:b.replace(b'west.xhtml',b'../../west.xhtml'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_remote(self):
        r=self.change('OPS/main.opf',lambda b:b.replace(b'west.xhtml',b'https://example.invalid/x'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_entity(self):
        r=self.change('OPS/west.xhtml',lambda b:b'<!DOCTYPE html>'+b);self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_skip_opt_in(self):
        def alter(b):return b.replace(b'href="east.xhtml" media-type="application/xhtml+xml"',b'href="east.xhtml" media-type="image/png"')
        self.assertEqual(self.change('OPS/main.opf',alter).returncode,2)
        r=self.change('OPS/main.opf',alter,'--skip-non-xhtml');self.assertEqual(r.returncode,0);self.assertNotIn('Café',r.stdout)
    def test_hidden_attribute(self):
        def alter(b):return b.replace(b'</body>',b'<p aria-hidden="true">private appendix</p></body>')
        r=self.change('OPS/west.xhtml',alter);self.assertEqual(r.returncode,0);self.assertNotIn('private appendix',r.stdout)
