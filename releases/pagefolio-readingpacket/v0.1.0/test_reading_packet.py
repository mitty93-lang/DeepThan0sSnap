import unittest,tempfile,subprocess,json,hashlib,zipfile,sys,shutil
from pathlib import Path
import demo,reading_packet as m
ROOT=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name)/'native';cls.pin,cls.imports,cls.selection=demo.setup(cls.d);cls.parent=cls.d/'parent.zip';cls.pr_sha=m.sha(cls.parent.read_bytes())
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def call(self,*a):return subprocess.run([sys.executable,'-B',str(ROOT/'reading_packet.py'),*map(str,a)],capture_output=True,text=True)
 def preview(self,sel=None):
  r=self.call('preview',self.parent,self.pin,sel or self.selection);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
 def test_native_exact_selection_and_order(self):
  self.assertEqual(len(self.imports),4);pre=self.preview();r=pre['selected'];self.assertEqual([x['text']for x in r['items']],['Blue cell','Winter Harbor']);self.assertEqual([x['channel']for x in r['items']],['embedded','ocr']);self.assertFalse(r['notes_included'])
  rev=json.loads(self.selection.read_text());rev['items'].reverse();p=self.d/'reversed.json';p.write_text(json.dumps(rev));self.assertEqual([x['text']for x in self.preview(p)['selected']['items']],['Winter Harbor','Blue cell'])
 def test_end_to_end_no_unselected_or_notes_and_exact_replay(self):
  pre=self.preview();out=self.d/'exact.zip';r=self.call('export',self.parent,self.pin,self.selection,pre['confirmation'],out);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(self.call('verify',self.parent,self.pin,self.selection,out).returncode,0);self.assertEqual(self.call('export',self.parent,self.pin,self.selection,pre['confirmation'],out).returncode,2)
  with zipfile.ZipFile(out)as z:
   self.assertEqual(sorted(z.namelist()),['SHA256SUMS','packet.json','reading.html'])
   for n in ('packet.json','reading.html'):
    b=z.read(n);self.assertIn(b'Blue cell',b);self.assertIn(b'Winter Harbor',b);self.assertNotIn(b'Red cell',b);self.assertNotIn(b'Fictional private review note',b);self.assertNotIn(b'Last paragraph',b)
  self.assertEqual(m.sha(self.parent.read_bytes()),self.pr_sha)
 def test_reject_pin_range_bool_duplicate_and_stale_confirmation(self):
  pre=self.preview();want=json.loads(self.selection.read_text());bad=self.d/'bad.json';out=self.d/'bad.zip'
  for k,v in [('doc','0'*64),('section_sha256','0'*64),('region_sha256','0'*64),('start',True),('end',100000),('region',False)]:
   x=json.loads(self.selection.read_text());x['items'][0][k]=v;bad.write_text(json.dumps(x));self.assertEqual(self.call('export',self.parent,self.pin,bad,pre['confirmation'],out).returncode,2);self.assertFalse(out.exists())
  want['items'].append(want['items'][0]);bad.write_text(json.dumps(want));self.assertEqual(self.call('preview',self.parent,self.pin,bad).returncode,2)
  bad.write_text('{"title":"a","title":"b","items":[]}');self.assertEqual(self.call('preview',self.parent,self.pin,bad).returncode,2)
  self.assertEqual(self.call('preview',self.parent,'0'*64,self.selection).returncode,2)
  x=json.loads(self.selection.read_text());x['title']='different';bad.write_text(json.dumps(x));self.assertEqual(self.call('export',self.parent,self.pin,bad,pre['confirmation'],out).returncode,2);self.assertFalse(out.exists())
 def test_literal_and_transport_tamper(self):
  x=json.loads(self.selection.read_text());x['title']='<script>literal</script>';p=self.d/'literal.json';p.write_text(json.dumps(x));pre=self.preview(p);out=self.d/'literal.zip';self.assertEqual(self.call('export',self.parent,self.pin,p,pre['confirmation'],out).returncode,0)
  with zipfile.ZipFile(out)as z:h=z.read('reading.html');self.assertIn(b'&lt;script&gt;',h);self.assertNotIn(b'<script>',h)
  altered=self.d/'altered.zip';altered.write_bytes(out.read_bytes()+b'junk');self.assertEqual(self.call('verify',self.parent,self.pin,p,altered).returncode,2)
  self.assertEqual(m.sha(self.parent.read_bytes()),self.pr_sha)
 def test_parent_inventory_and_symlink_holds(self):
  with zipfile.ZipFile(self.parent)as z:
   files={n:z.read(n)for n in z.namelist()}
  r=json.loads(files["evidence.json"]);r["sections"].pop();files["evidence.json"]=m.enc(r)
  files["SHA256SUMS"]="".join(f"{m.sha(b)}  {n}\n"for n,b in sorted(files.items())if n!="SHA256SUMS").encode()
  bad=self.d/"rehashed-parent.zip"
  with zipfile.ZipFile(bad,"w")as z:
   for n,b in sorted(files.items()):
    zi=zipfile.ZipInfo(n,(2020,1,1,0,0,0));zi.create_system=3;zi.external_attr=0o100644<<16;z.writestr(zi,b)
  self.assertEqual(self.call("preview",bad,m.sha(bad.read_bytes()),self.selection).returncode,2)
  link=self.d/"parent-link.zip";link.symlink_to(self.parent);self.assertEqual(self.call("preview",link,self.pin,self.selection).returncode,2)
 def test_package_manifest_guards(self):
  c=self.d/"copy";shutil.copytree(ROOT,c);mfile=c/"SHA256SUMS";orig=mfile.read_bytes();out=self.d/"bad-package.zip"
  def build():return subprocess.run([sys.executable,"-OB",str(c/"package.py"),str(out)],capture_output=True)
  mfile.write_bytes(b"".join(x for x in orig.splitlines(keepends=True)if not x.endswith(b"  reading_packet.py\n")));self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
  mfile.unlink();mfile.mkdir();self.assertNotEqual(build().returncode,0);mfile.rmdir();saved=c/"original";saved.write_bytes(orig);mfile.symlink_to(saved);self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
