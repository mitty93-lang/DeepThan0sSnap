import json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from commandloom import compile_commands,strict

ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def fixture(self):return json.loads((ROOT/'example.json').read_text())
    def test_native_layout(self):
        r=compile_commands(self.fixture())
        self.assertEqual(list(r),[Path('docs/review.md'),Path('release-notes.md')])
        self.assertTrue(r[Path('docs/review.md')].startswith('---\ndescription: "Review a documentation excerpt"\n---\n\n'))
    def test_rejects_runtime_markers(self):
        for fragment in ('@file','!'+chr(96)+'command'+chr(96),'$ARGUMENTS','$1'):
            with self.subTest(fragment=fragment),self.assertRaisesRegex(ValueError,'runtime markers'):
                d=self.fixture(); d['commands']['docs/review']['prompt']=fragment;compile_commands(d)
    def test_description_metadata_is_a_single_scalar(self):
        d=self.fixture(); row=d['commands']['docs/review']; row['description']='Quote "x": true'
        head=compile_commands(d)[Path('docs/review.md')].splitlines()[1]
        self.assertEqual(json.loads(head.removeprefix('description: ')),row['description'])
        row['description']='safe\nsubagent: true'
        with self.assertRaises(ValueError):compile_commands(d)
    def test_traversal_and_duplicates(self):
        for k in ('../good','a/../../b','A','a/b/c/d/e','/cmd','nul'):
            with self.subTest(k=k),self.assertRaises(ValueError):
                d=self.fixture();d['commands'][k]=d['commands'].pop('release-notes');compile_commands(d)
        with self.assertRaises(ValueError):json.loads('{"a":1,"a":2}',object_pairs_hook=strict)
    def test_override_fields_rejected(self):
        d=self.fixture(); d['commands']['release-notes']['agent']='build'
        with self.assertRaises(ValueError):compile_commands(d)
    def test_cli_package_and_existing_project_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);project=t/'.opencode'/'commands';project.mkdir(parents=True)
            marker=project/'release-notes.md';marker.write_text('unchanged')
            cmd=[sys.executable,str(ROOT/'commandloom.py'),str(ROOT/'example.json'),tmp]
            a=json.loads(subprocess.check_output(cmd));b=json.loads(subprocess.check_output(cmd))
            self.assertNotEqual(a['package'],b['package'])
            self.assertEqual(marker.read_text(),'unchanged')
            for k,value in compile_commands(self.fixture()).items():
                self.assertEqual((Path(a['package'])/'.opencode'/'commands'/k).read_text(),value)
    def test_bad_cli_never_creates_staging_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'bad.json';f.write_text('{"commands":{}}')
            r=subprocess.run([sys.executable,str(ROOT/'commandloom.py'),str(f),tmp],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''))
            self.assertEqual(list(Path(tmp).iterdir()),[f])
