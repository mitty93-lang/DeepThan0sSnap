import hashlib,json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from drafttrace import analyze,html,select,unique

ROOT=Path(__file__).resolve().parent
DEMO=ROOT/'example'
def doc(data,exact='café',**opts):
    return dict(sources={'note':{'title':'<img src=test>','sha256':hashlib.sha256(data).hexdigest()}},
                claims=[{'id':'claim','claim':'<script>literal</script>','citations':[{'source':'note','exact':exact,**opts}]}])
class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.f=self.root/'note.txt'
    def test_golden_json(self):
        self.assertEqual(analyze(json.loads((DEMO/'claims.json').read_text()),DEMO/'sources'),json.loads((DEMO/'expected.json').read_text()))
    def test_disambiguate(self):
        text='before common after vs before common final'
        self.assertEqual(select(text,{'exact':'common'})[0],'ambiguous')
        self.assertEqual(select(text,{'exact':'common','prefix':'before ','suffix':' after'}),('located',(7,13)))
    def test_overlapping(self):
        self.assertEqual(select('aaa',{'exact':'aa'})[0],'ambiguous')
    def test_quote_budget(self):
        self.assertEqual(select('a'*10001,{'exact':'a','suffix':'z'})[0],'too_many_candidates')
    def test_utf8_crlf_and_offsets(self):
        data='pré\r\ncafé\rtrès'.encode()
        self.f.write_bytes(data)
        a=analyze(doc(data,'café\ntrès'),self.root)['claims'][0]['citations'][0]
        self.assertEqual((a['start_char'],a['end_char'],a['start_line'],a['end_line']),(4,13,2,3))
    def test_changed_source_disallows_literal_match(self):
        data='café'.encode()
        self.f.write_bytes(data+b'!')
        self.assertEqual(analyze(doc(data),self.root)['claims'][0]['citations'][0]['status'],'source_changed')
    def test_missing_and_symlink(self):
        data='café'.encode()
        for mode in (None,'symlink'):
            if mode:
                (self.root/'other').write_bytes(data)
                self.f.symlink_to(self.root/'other')
            self.assertEqual(analyze(doc(data),self.root)['claims'][0]['citations'][0]['status'],'source_missing')
    def test_no_citations_and_bad_keys(self):
        d=doc(b't')
        d['claims'][0]['citations']=[]
        self.assertEqual(analyze(d,self.root)['summary'],{'evidence_gap':1})
        d['sources']['../path']=d['sources'].pop('note')
        with self.assertRaises(ValueError): analyze(d,self.root)
        with self.assertRaises(ValueError): json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
    def test_escaped_html(self):
        data=b'<script>alert(1)</script>'
        self.f.write_bytes(data)
        h=html(analyze(doc(data,data.decode()),self.root))
        self.assertNotIn('<script>',h)
        self.assertNotIn('<img',h)
        self.assertIn('&lt;script&gt;',h)
    def test_cli_json_html_and_gap_status(self):
        cmd=[sys.executable,str(ROOT/'drafttrace.py'),str(DEMO/'claims.json'),str(DEMO/'sources')]
        for mode,code,path in (([],0,'expected.json'),(['--require-all'],1,'expected.json'),(['--format','html'],0,'review.html')):
            r=subprocess.run(cmd+mode,capture_output=True)
            self.assertEqual(r.returncode,code)
            self.assertEqual(r.stdout,(DEMO/path).read_bytes())
    def test_manifest_errors_distinguished(self):
        cmd=[sys.executable,str(ROOT/'drafttrace.py'),str(self.root/'missing'),str(self.root)]
        r=subprocess.run(cmd,capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(r.stdout,b'')
