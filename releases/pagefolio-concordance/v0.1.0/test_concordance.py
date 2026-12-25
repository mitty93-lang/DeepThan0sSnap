import tempfile,unittest,subprocess,sys,zipfile,json
from pathlib import Path
import demo,concordance as c,reading_packet as p,native_demo as nd,package
class Desk(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.d=Path(cls.tmp.name)/'native';cls.pin,cls.req=demo.setup(cls.d)
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def payload(self,req=None):return c.compile_matrix(self.d/'parent.zip',self.pin,p.enc(req or self.req))
 def test_literal_matrix(self):
  r=self.payload();titles={x['doc']:x['title']for x in r['documents']}
  got={(titles[x['doc']],x['phrase']):x['count']for x in r['cells']}
  expected={(d,q):0 for d in ('pdf','png','docx','pptx')for q in self.req['phrases']}
  expected.update({('pdf','Winter Harbor'):1,('png','Winter Harbor'):1,('docx','Blue cell'):1,('pptx','First slide'):1})
  self.assertEqual(got,expected)
  for x in r['cells']:
   for z in x['citations']:
    self.assertEqual(z['text'].casefold(),x['phrase'].casefold());self.assertEqual(z['end']-z['start'],len(x['phrase'].split()))
 def test_channels_and_order(self):
  q=dict(self.req,channels=['ocr'],documents=list(reversed(self.req['documents'])));r=self.payload(q)
  self.assertEqual([d['doc']for d in r['documents']],q['documents'])
  self.assertTrue(all(x['status']=='no_selected_channel_regions'for x in r['cells'][:8]))
  self.assertEqual(sum(x['count']for x in r['cells']),2)
  q=dict(self.req,channels=['embedded']);r=self.payload(q)
  self.assertTrue(all(x['status']=='no_selected_channel_regions'for x in r['cells'][4:8]))
  self.assertEqual(sum(x['count']for x in r['cells']),2)
 def test_boundaries(self):
  for q in [dict(self.req,documents=[self.req['documents'][0]]*2),dict(self.req,documents=['0'*64,self.req['documents'][0]]),dict(self.req,phrases=['Blue cell','blue  CELL']),dict(self.req,channels=['unknown']),dict(self.req,phrases=['']),dict(self.req,phrases=[True])]:
   with self.assertRaises(ValueError):self.payload(q)
 def test_no_cross_region_matches(self):
  q=dict(self.req,phrases=['Red cell Blue cell','Winter Harbor Garden Notes','Second slide First slide','BLUE CELL'])
  r=self.payload(q);self.assertEqual(sum(x['count']for x in r['cells']),1)
 def test_cli_replay(self):
  s=Path(c.__file__);args=(self.d/'parent.zip',self.pin,self.d/'query.json')
  pre=nd.call(s,'preview',*args);out=self.d/'actual.zip'
  got=nd.call(s,'export',*args,pre['confirmation'],out);self.assertEqual(got,nd.call(s,'verify',*args,out))
  with zipfile.ZipFile(out)as z:
   self.assertEqual(set(z.namelist()),{'matrix.json','concordance.html','SHA256SUMS'});self.assertIsNone(z.testzip());b=z.read('matrix.json')+z.read('concordance.html')
   self.assertNotIn(b'Fictional private review note',b);self.assertNotIn(b'Last paragraph',b)
  def held(*a):self.assertEqual(subprocess.run([sys.executable,'-B',str(s),*map(str,a)],capture_output=True).returncode,2)
  held('export',*args,'0'*64,self.d/'held.zip');self.assertFalse((self.d/'held.zip').exists())
  held('export',*args,pre['confirmation'],out)
  held('verify',args[0],'0'*64,args[2],out)
  bad=self.d/'bad.zip';bad.write_bytes(out.read_bytes()+b'x');held('verify',*args,bad)
  q=self.d/'literal.json';q.write_bytes(p.enc(dict(self.req,title='<script>literal</script>')));_,_,b=c.output(args[0],self.pin,q)
  import io
  with zipfile.ZipFile(io.BytesIO(b))as z:self.assertIn(b'&lt;script&gt;literal&lt;/script&gt;',z.read('concordance.html'))
 def test_strict_packager(self):
  with tempfile.TemporaryDirectory()as td:
   a=Path(td)/'a.zip';b=Path(td)/'b.zip';self.assertEqual(package.build(a),package.build(b));self.assertEqual(a.read_bytes(),b.read_bytes())
   import shutil
   root=Path(td)/'source';shutil.copytree(package.ROOT,root)
   base=root/'SHA256SUMS';raw=base.read_bytes();base.write_bytes(bytes([10]).join(raw.splitlines()[1:])+bytes([10]))
   def held():
    r=subprocess.run([sys.executable,'-OB',str(root/'package.py'),str(Path(td)/'bad.zip')],capture_output=True)
    self.assertNotEqual(r.returncode,0);self.assertFalse((Path(td)/'bad.zip').exists())
   held();base.unlink();base.symlink_to(package.ROOT/'SHA256SUMS');held()
   base.unlink();base.write_bytes(raw);q=root/'native_demo.py';q.unlink();q.symlink_to(package.ROOT/'native_demo.py');held()
if __name__=='__main__':unittest.main()
