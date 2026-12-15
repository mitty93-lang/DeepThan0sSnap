import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
R=Path(__file__).resolve().parent
E=R/'example.json'
class Test(unittest.TestCase):
    def invoke(self,*args,src=E):
        return subprocess.run([sys.executable,'-I',str(R/'threadbranch.py'),str(src),*args],capture_output=True,text=True)
    def edit(self,fn):
        with tempfile.TemporaryDirectory() as d:
            q=Path(d)/'x';x=json.loads(E.read_text());fn(x);q.write_text(json.dumps(x));return self.invoke(src=q)
    def test_current(self):
        r=self.invoke('--format','json');self.assertEqual(r.returncode,0)
        v=json.loads(r.stdout);self.assertEqual([i['node'] for i in v['messages']],['edit','edited-answer'])
        self.assertIn('Do not make a reservation',v['messages'][0]['text'])
    def test_sibling(self):
        r=self.invoke('--tip','old-answer');self.assertEqual(r.returncode,0)
        self.assertEqual(r.stdout,'[1] user\nBook the east reading room?\n\n[2] assistant\nEast reading room.\n\n')
    def test_unknown_tip(self):
        r=self.invoke('--tip','absent');self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_cycle(self):
        r=self.edit(lambda x:x['mapping']['root'].__setitem__('parent','edited-answer'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_missing_ancestor(self):
        r=self.edit(lambda x:x['mapping'].pop('edit'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_mixed_visible(self):
        r=self.edit(lambda x:x['mapping']['edit']['message']['content']['parts'].append({'asset_pointer':'ignored'}));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_bad_other_branch_ignored(self):
        r=self.edit(lambda x:x['mapping'].__setitem__('draft',None));self.assertEqual(r.returncode,0);self.assertIn('west',r.stdout)
