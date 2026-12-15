import subprocess,sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
R=Path(__file__).resolve().parent
F=R/'library.docx'
def cli(p=F):return subprocess.run([sys.executable,'-I',str(R/'noteanchor.py'),str(p)],capture_output=True,text=True)
class Test(unittest.TestCase):
    def edit(self,path,fun):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/'changed.docx'
            with ZipFile(F) as z,ZipFile(q,'w') as t:
                for f in z.namelist():
                    b=z.read(f);t.writestr(f,fun(b) if f==path else b)
            return cli(q)
    def test_actual_links(self):
        r=cli();self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('Café &amp; map.<sup><a id="cite-7-1" href="#note-7">1</a></sup>',r.stdout)
        self.assertIn('href="#cite-3-1"',r.stdout)
        self.assertLess(r.stdout.index('id="note-7"'),r.stdout.index('id="note-3"'))
    def test_literal_note(self):
        r=cli();self.assertIn('&lt;Local map &amp; rules&gt;',r.stdout);self.assertNotIn('<Local map',r.stdout)
    def test_dangling(self):
        r=self.edit('word/document.xml',lambda b:b.replace(b'w:id="7"',b'w:id="9"'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_duplicate_definition(self):
        r=self.edit('word/footnotes.xml',lambda b:b.replace(b'w:id="3"',b'w:id="7"'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_external(self):
        r=self.edit('word/_rels/document.xml.rels',lambda b:b.replace(b'Target="footnotes.xml"',b'Target="https://example.invalid" TargetMode="External"'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_outside_part(self):
        r=self.edit('word/_rels/document.xml.rels',lambda b:b.replace(b'Target="footnotes.xml"',b'Target="../footnotes.xml"'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_dtd(self):
        r=self.edit('word/document.xml',lambda b:b'<!DOCTYPE doc>'+b);self.assertEqual((r.returncode,r.stdout),(2,''))
