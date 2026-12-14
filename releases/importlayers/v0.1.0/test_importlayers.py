import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from importlayers import report
R=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def build(self,files):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=Path(t.name);mods={}
  for n,(pak,text)in files.items():
   f=p/(n.replace('.','/')+('/__init__.py'if pak else '.py'));f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);mods[n]=pak
  return p,dict(modules=mods)
 def test_fixture_layers(self):
  a=report(json.loads((R/'example.json').read_text()),R/'demo')
  self.assertEqual(a['dependency_first_layers'],[['readings'],['dashboard']])
 def test_relative_package(self):
  p,d=self.build({'pkg':(True,''),'pkg.a':(False,'from . import b'),'pkg.b':(False,'')})
  self.assertEqual(report(d,p)['sources']['pkg.a']['depends_on'],['pkg','pkg.b'])
 def test_cycles_vs_blocked(self):
  p,d=self.build({'a':(False,'import b'),'b':(False,'import a'),'c':(False,'import a'),'d':(False,'import external'),'e':(False,'import e')})
  a=report(d,p);self.assertEqual(a['cyclic_components'],[['a','b'],['e']]);self.assertEqual(a['blocked_by_cycles'],['c']);self.assertEqual(a['dependency_first_layers'],[['d']])
 def test_does_not_import(self):
  p,d=self.build({'x':(False,'raise RuntimeError("never execute")')})
  self.assertEqual(report(d,p)['dependency_first_layers'],[['x']])
 def test_symlink_invalid_name_and_bad_syntax(self):
  p,d=self.build({'a':(False,'bad !')})
  with self.assertRaisesRegex(ValueError,'malformed'):report(d,p)
  (p/'other.py').write_text('');(p/'a.py').unlink();(p/'a.py').symlink_to('other.py')
  with self.assertRaisesRegex(ValueError,'symlink'):report(d,p)
  with self.assertRaises(ValueError):report(dict(modules={'../bad':False}),p)
 def test_cli(self):
  c=[sys.executable,str(R/'importlayers.py'),str(R/'example.json'),str(R/'demo')]
  a=subprocess.run(c,check=True,capture_output=True);self.assertEqual(a.stdout,(R/'EXPECTED.json').read_bytes())
  a=subprocess.run(c[:2]+['missing','missing'],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
