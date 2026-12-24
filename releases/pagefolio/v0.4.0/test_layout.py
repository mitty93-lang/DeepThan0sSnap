# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib,json,sqlite3,subprocess,sys,tempfile,unittest,zipfile,itertools
from pathlib import Path
from fixtures import fixture
from layout import matches
ROOT=Path(__file__).parent
class Native(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.files=fixture(cls.root);cls.db=cls.root/'library.sqlite';cls.ids={}
  for kind in ('pdf','png','docx','pptx'):
   f=cls.files[kind];pin=hashlib.sha256(f.read_bytes()).hexdigest();cls.ids[kind]=pin
   z=cls.call('add',f,pin,kind)
   assert z['doc']==pin
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 @classmethod
 def call(cls,*args,ok=True,db=None):
  r=subprocess.run([sys.executable,'-B',str(ROOT/'layout.py'),'--db',str(db or cls.db),*map(str,args)],capture_output=True,text=True,timeout=120)
  if r.returncode!=(0 if ok else 2):raise AssertionError(r.stderr+'\n'+r.stdout)
  return json.loads(r.stdout) if ok else r.stderr
 def test_native_four_formats_and_page_provenance(self):
  docs=self.call('list');self.assertEqual({x['kind'] for x in docs},{'pdf','image','docx','pptx'})
  self.assertEqual(sum(x['sections'] for x in docs),6)
  for k,n in [('pdf',2),('png',1),('docx',1),('pptx',2)]:
   for i in range(1,n+1):
    pg=self.call('page',self.ids[k],i);self.assertEqual(pg['doc'],self.ids[k]);self.assertEqual(len(pg['sha256']),64)
    for r in pg['regions']:self.assertEqual(len(r['sha256']),64)
 def test_native_mixed_pdf_and_image_ocr(self):
  rows=self.call('search','Winter Harbor','--channel','ocr')
  self.assertEqual({x['doc'] for x in rows},{self.ids['pdf'],self.ids['png']})
  self.assertTrue(all(x['section']==1 for x in rows))
  self.assertTrue(all(w['box'] is not None and w['confidence']>0 for x in rows for w in x['words']))
  self.assertEqual(self.call('search','Second page','--channel','embedded')[0]['section'],2)
 def test_no_cross_layout_or_channel(self):
  self.assertEqual(self.call('search','column Right','--channel','embedded'),[])
  self.assertEqual(self.call('search','cell Blue'),[])
  self.assertEqual(self.call('search','Harbor Garden','--channel','ocr'),[])
 def test_word_table_cells_and_slide_order(self):
  rows=self.call('search','Blue cell');self.assertEqual(len(rows),1);self.assertIn('/row/1/cell/2/',rows[0]['path'])
  x=self.call('search','First slide')[0];self.assertEqual(x['section'],1);self.assertEqual(x['words'][0]['box'],[.1,.2,.5,.5])
  self.assertEqual(self.call('search','Second slide')[0]['section'],2)
 def test_note_exact_pin_and_bundle(self):
  x=self.call('search','Red cell')[0];args=[x['doc'],x['section'],x['region'],x['region_sha256'],x['start'],x['end']]
  self.call('note',*args,'<review> original')
  self.call('note',*args[:3],'0'*64,*args[4:],'bad',ok=False)
  z=self.root/'review.zip';v=self.call('export',z);self.assertEqual(v['notes'],1);self.assertEqual(v['sha256'],hashlib.sha256(z.read_bytes()).hexdigest())
  self.assertEqual(self.call('verify-export',z,v['sha256'])['status'],'verified')
  self.call('verify-export',z,'0'*64,ok=False)
  z2=self.root/'review2.zip';self.call('export',z2);self.assertEqual(z.read_bytes(),z2.read_bytes());self.call('export',z,ok=False)
  with zipfile.ZipFile(z) as a:
   h=a.read('review.html').decode();self.assertIn('&lt;review&gt;',h);self.assertNotIn('<review>',h)
   r=json.loads(a.read('evidence.json'));self.assertEqual(len(r['sections']),6)
 def test_external_macro_wrong_pin_refused(self):
  for k in ('bad','macro'):
   f=self.files[k];self.call('add',f,hashlib.sha256(f.read_bytes()).hexdigest(),k,ok=False)
  self.call('add',self.files['docx'],'0'*64,'wrong',ok=False)
  self.assertEqual(len(self.call('list')),4)
 def test_stored_digest_tamper_and_section_relabel(self):
  dst=self.root/'tamper.sqlite'
  with sqlite3.connect(self.db) as src,sqlite3.connect(dst) as c:src.backup(c)
  with sqlite3.connect(dst) as c:
   raw=c.execute('SELECT data FROM sections WHERE doc=? AND number=1',(self.ids['docx'],)).fetchone()[0]
   a=json.loads(raw);a['regions'][0]['words'][0]['text']='forged';c.execute('UPDATE sections SET data=? WHERE doc=? AND number=1',(json.dumps(a),self.ids['docx']))
  self.call('verify',db=dst,ok=False)
 def test_inventory_loss_and_orphans_refused(self):
  changes=[
   ("DELETE FROM sections WHERE doc=? AND number=2",(self.ids['pptx'],)),
   ("DELETE FROM sections WHERE doc=?",(self.ids['pptx'],)),
   ("DELETE FROM sections WHERE doc=?",(self.ids['docx'],)),
   ("INSERT INTO sections SELECT ?,number,data FROM sections WHERE doc=? AND number=1",("0"*64,self.ids['docx'])),
   ("UPDATE docs SET bytes=bytes+1 WHERE id=?",(self.ids['pptx'],)),
   ("DELETE FROM inventory",()),
  ]
  for i,(sql,args) in enumerate(changes):
   dst=self.root/f'loss{i}.sqlite'
   with sqlite3.connect(self.db) as src,sqlite3.connect(dst) as c:src.backup(c)
   with sqlite3.connect(dst) as c:c.execute(sql,args)
   self.call('verify',db=dst,ok=False)
   self.call('list',db=dst,ok=False)
   self.call('export',self.root/f'loss{i}.zip',db=dst,ok=False)
   self.assertFalse((self.root/f'loss{i}.zip').exists())
 def test_note_inventory_loss_and_change_refused(self):
  for i,sql in enumerate(("DELETE FROM notes","UPDATE notes SET text='changed'","UPDATE notes SET section=400")):
   dst=self.root/f'note-loss{i}.sqlite'
   with sqlite3.connect(self.db) as src,sqlite3.connect(dst) as c:src.backup(c)
   x=self.call('search','Blue cell',db=dst)[0]
   self.call('note',x['doc'],x['section'],x['region'],x['region_sha256'],x['start'],x['end'],'persistent note',db=dst)
   with sqlite3.connect(dst) as c:c.execute(sql)
   self.call('notes',db=dst,ok=False)
   self.call('verify',db=dst,ok=False)
   self.call('export',self.root/f'note-loss{i}.zip',db=dst,ok=False)
 def test_prior_missing_inventory_refused(self):
  dst=self.root/'prior.sqlite'
  with sqlite3.connect(self.db) as src,sqlite3.connect(dst) as c:src.backup(c)
  with sqlite3.connect(dst) as c:c.execute('DROP TABLE inventory')
  self.call('verify',db=dst,ok=False)
 def test_partial_export_with_current_inventory_refused(self):
  z=self.root/'inventory-export.zip';self.call('export',z)
  with zipfile.ZipFile(z) as a:
   data={n:a.read(n) for n in ('evidence.json','review.html')}
  doc=json.loads(data['evidence.json']);doc['sections']=[s for s in doc['sections'] if not (s['doc']==self.ids['pptx'] and s['section']==2)]
  for d in doc['documents']:
   if d['doc']==self.ids['pptx']:d['sections']=1
  data['evidence.json']=json.dumps(doc,sort_keys=True,separators=(',',':')).encode()+b'\n'
  data['SHA256SUMS']=''.join(f'{hashlib.sha256(v).hexdigest()}  {k}\n' for k,v in sorted(data.items())).encode()
  changed=self.root/'missing-export.zip'
  with zipfile.ZipFile(changed,'w') as a:
   for n,b in data.items():a.writestr(n,b)
  self.call('verify-export',changed,hashlib.sha256(changed.read_bytes()).hexdigest(),ok=False)
 def test_independent_248_word_sequence_cases(self):
  count=0
  for n in range(1,6):
   for row in itertools.product('ab',repeat=n):
    ws=[{'text':x} for x in row]
    for q in ('a','b','a b','b a'):
     qv=q.replace(' ','');ref=[(i,i+len(qv)) for i in range(n) if ''.join(row)[i:i+len(qv)]==qv]
     self.assertEqual(matches(ws,q),ref);count+=1
  self.assertEqual(count,248)
if __name__=='__main__':unittest.main()
