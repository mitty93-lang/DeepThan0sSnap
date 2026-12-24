# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib,itertools,json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from fixtures import fixture
from notebook_review import diff
P=Path(__file__).parent
class Native(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'work.sqlite';self.a=fixture(self.d/'v1.ipynb',1);self.b=fixture(self.d/'v2.ipynb',2);self.spec=self.d/'selection.json'
  self.call('init')
 def tearDown(self):self.t.cleanup()
 def call(self,*args,ok=True):
  p=subprocess.run([sys.executable,'-B',str(P/'notebook_review.py'),'--db',str(self.db),*map(str,args)],capture_output=True,text=True,timeout=15)
  self.assertEqual(p.returncode,0 if ok else 2,p.stderr);self.assertIn('Adam Joseph Rivers',p.stderr)
  return json.loads(p.stdout) if ok else p.stderr
 def pin(self,p):return hashlib.sha256(p.read_bytes()).hexdigest()
 def add(self,rev=1,name='work',source=None,cells=None):
  source=source or (self.a if rev==1 else self.b);cells=cells or (['overview','steps'] if rev==1 else ['steps','overview','new'])
  return self.call('add',name,rev,'Workshop',source,self.pin(source),*cells)
 def selection(self,include=True,cells=None):
  self.spec.write_text(json.dumps([{'name':'work','revision':1,'cells':cells or ['overview','steps'],'include_notes':include}]))
 def test_complete_native_handoff(self):
  self.add();r=self.call('read','work',1);self.call('note','work',1,'overview',r['cells'][0]['sha256'],'public review note')
  self.add(2);self.selection();p=self.call('preview',self.spec);z=self.d/'delivery.zip';v=self.call('export',self.spec,p['confirmation'],z)
  self.assertEqual(v['sha256'],self.pin(z));self.assertEqual(self.call('verify-export',z,v['sha256'])['confirmation'],p['confirmation'])
  self.assertEqual(self.call('verify')['notes'],1)
  with zipfile.ZipFile(z) as a:
   body=a.read('documents/MANIFEST.json');raw=body+b''.join(a.read(n) for n in a.namelist() if n.endswith('.html'))
   self.assertIn(b'public review note',body);self.assertIn(b'&lt;literal&gt;',raw)
   for marker in (b'Unselected narrative marker',b'Fictional code marker',b'fictional-output-marker',b'fictional-top-marker',b'fictional-metadata'):self.assertNotIn(marker,raw)
 def test_persistent_only_selected_markdown(self):
  self.add();data=self.db.read_bytes()
  for marker in (b'Unselected narrative marker',b'Fictional code marker',b'fictional-output-marker',b'fictional-top-marker',b'fictional-metadata'):self.assertNotIn(marker,data)
  self.assertEqual(len(self.call('search','harbor')),1);self.assertEqual(self.call('search','unselected'),[])
 def test_compare_move_change_and_add(self):
  self.add();self.add(2);r={x['cell']:x['changes'] for x in self.call('compare','work',1,2)}
  self.assertEqual(r,{'new':['added'],'overview':['moved'],'steps':['changed','moved']})
 def test_reject_wrong_pin_code_duplicate_and_revision(self):
  self.call('add','work',1,'Workshop',self.a,'0'*64,'overview',ok=False)
  self.call('add','work',1,'Workshop',self.a,self.pin(self.a),'code',ok=False)
  self.call('add','work',1,'Workshop',self.a,self.pin(self.a),'overview','overview',ok=False)
  self.call('add','work',2,'Workshop',self.a,self.pin(self.a),'overview',ok=False)
  self.add();self.call('add','WORK',2,'Workshop',self.b,self.pin(self.b),'overview',ok=False)
 def test_selection_bound_new_note_and_no_overwrite(self):
  self.add();self.selection();p=self.call('preview',self.spec);r=self.call('read','work',1);self.call('note','work',1,'steps',r['cells'][1]['sha256'],'new note')
  z=self.d/'delivery.zip';self.call('export',self.spec,p['confirmation'],z,ok=False);self.assertFalse(z.exists())
  p=self.call('preview',self.spec);v=self.call('export',self.spec,p['confirmation'],z)
  self.call('export',self.spec,p['confirmation'],z,ok=False);self.assertEqual(self.pin(z),v['sha256'])
 def test_exclude_notes_and_same_output(self):
  self.add();r=self.call('read','work',1);self.call('note','work',1,'steps',r['cells'][1]['sha256'],'excluded note')
  self.selection(False,['steps']);p=self.call('preview',self.spec)
  for n in ('part1.zip','part2.zip'):self.call('export',self.spec,p['confirmation'],self.d/n)
  a=self.d/'part1.zip';b=self.d/'part2.zip';self.assertEqual(a.read_bytes(),b.read_bytes())
  with zipfile.ZipFile(a) as z:self.assertNotIn(b'excluded note',z.read('documents/MANIFEST.json'))
 def test_tampered_digest_note_and_archive(self):
  self.add();r=self.call('read','work',1);self.call('note','work',1,'steps','0'*64,'bad note',ok=False)
  self.selection();p=self.call('preview',self.spec);z=self.d/'delivery.zip';v=self.call('export',self.spec,p['confirmation'],z)
  z.write_bytes(z.read_bytes()+b'bad');self.call('verify-export',z,v['sha256'],ok=False)
 def test_inventory_loss_holds_all_reads(self):
  self.add();self.add(2)
  with sqlite3.connect(self.db) as c:c.execute('DELETE FROM revisions WHERE rev=2')
  self.call('list',ok=False);self.call('verify',ok=False);self.call('search','harbor',ok=False)
 def test_notebook_attachment_reference_held(self):
  x=json.loads(self.a.read_text());x['cells'][0]['source']='![example](attachment:file.png)';self.a.write_text(json.dumps(x))
  self.call('add','work',1,'Workshop',self.a,self.pin(self.a),'overview',ok=False)
 def test_rehashed_modified_html_still_refused(self):
  self.add();self.selection();p=self.call('preview',self.spec);z=self.d/'delivery.zip';self.call('export',self.spec,p['confirmation'],z)
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  n='documents/reading/work-r1.html';payload[n]=b'<html>altered</html>'
  r=json.loads(payload['ENVELOPE.json'])
  for entry in r['documents']:
   if 'documents/'+entry['path']==n:entry['bytes']=len(payload[n]);entry['sha256']=hashlib.sha256(payload[n]).hexdigest()
  payload['ENVELOPE.json']=json.dumps(r,indent=2).encode()+b'\n'
  bad=self.d/'bad.zip'
  with zipfile.ZipFile(bad,'w') as a:
   for n,b in payload.items():a.writestr(n,b)
  self.call('verify-export',bad,self.pin(bad),ok=False)
 def test_rehashed_cross_document_duplicate_note_id_refused(self):
  self.add();self.add(name='second')
  for name in ('work','second'):
   r=self.call('read',name,1);self.call('note',name,1,'overview',r['cells'][0]['sha256'],'review '+name)
  self.spec.write_text(json.dumps([{'name':name,'revision':1,'cells':['overview'],'include_notes':True} for name in ('second','work')]))
  p=self.call('preview',self.spec);z=self.d/'delivery.zip';v=self.call('export',self.spec,p['confirmation'],z)
  self.call('verify-export',z,v['sha256'])
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  n='documents/MANIFEST.json';m=json.loads(payload[n]);self.assertEqual([x['notes'][0]['id'] for x in m['documents']],[2,1])
  m['documents'][1]['notes'][0]['id']=2
  payload[n]=(json.dumps(m,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
  env=json.loads(payload['ENVELOPE.json'])
  for entry in env['documents']:
   if 'documents/'+entry['path']==n:entry['bytes']=len(payload[n]);entry['sha256']=hashlib.sha256(payload[n]).hexdigest()
  payload['ENVELOPE.json']=json.dumps(env,indent=2).encode()+b'\n'
  bad=self.d/'bad-cross-doc.zip'
  with zipfile.ZipFile(bad,'w') as a:
   for k,b in payload.items():a.writestr(k,b)
  self.call('verify-export',bad,self.pin(bad),ok=False)
 def test_rehashed_note_order_and_bounds_refused(self):
  self.add();r=self.call('read','work',1)
  for txt in ('first','second'):self.call('note','work',1,'overview',r['cells'][0]['sha256'],txt)
  self.selection();p=self.call('preview',self.spec);z=self.d/'delivery.zip';self.call('export',self.spec,p['confirmation'],z)
  with zipfile.ZipFile(z) as a:original={n:a.read(n) for n in a.namelist()}
  n='documents/MANIFEST.json'
  for i,change in enumerate(('reverse','range')):
   payload=dict(original);m=json.loads(payload[n])
   if change=='reverse':m['documents'][0]['notes'].reverse()
   else:m['documents'][0]['notes'][1]['id']=2049
   payload[n]=(json.dumps(m,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
   env=json.loads(payload['ENVELOPE.json'])
   for entry in env['documents']:
    if 'documents/'+entry['path']==n:entry['bytes']=len(payload[n]);entry['sha256']=hashlib.sha256(payload[n]).hexdigest()
   payload['ENVELOPE.json']=json.dumps(env,indent=2).encode()+b'\n'
   bad=self.d/f'bad-notes-{i}.zip'
   with zipfile.ZipFile(bad,'w') as a:
    for k,b in payload.items():a.writestr(k,b)
   self.call('verify-export',bad,self.pin(bad),ok=False)
 def test_rehashed_casefold_alias_across_revisions_refused(self):
  self.add();self.add(2)
  for rev in (1,2):
   r=self.call('read','work',rev);cell=next(x for x in r['cells'] if x['id']=='overview')
   self.call('note','work',rev,'overview',cell['sha256'],'revision review')
  self.spec.write_text(json.dumps([{'name':'work','revision':rev,'cells':['overview'],'include_notes':True} for rev in (1,2)]))
  p=self.call('preview',self.spec);z=self.d/'same-case.zip';v=self.call('export',self.spec,p['confirmation'],z)
  self.assertEqual(self.call('verify-export',z,v['sha256'])['documents'],2)
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  n='documents/MANIFEST.json';m=json.loads(payload[n]);self.assertEqual([x['name'] for x in m['documents']],['work','work'])
  m['documents'][1]['name']='WORK'
  for note in m['documents'][1]['notes']:note['name']='WORK'
  payload[n]=(json.dumps(m,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
  # NotebookLeaf renders title and selected cell text, not the notebook name; identical generated HTML moves with the aliased record.
  payload['documents/reading/WORK-r2.html']=payload.pop('documents/reading/work-r2.html')
  env={'schema':'docenvelope.v1','documents':[{'path':k.removeprefix('documents/'),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for k,b in sorted(payload.items()) if k.startswith('documents/')]}
  payload['ENVELOPE.json']=json.dumps(env,indent=2).encode()+b'\n'
  bad=self.d/'alias.zip'
  with zipfile.ZipFile(bad,'w') as a:
   for k,b in payload.items():a.writestr(k,b)
  self.assertIn('case-colliding notebook names',self.call('verify-export',bad,self.pin(bad),ok=False))
 def test_rehashed_manifest_and_total_note_limits_refused(self):
  self.add();r=self.call('read','work',1);self.call('note','work',1,'overview',r['cells'][0]['sha256'],'initial')
  self.selection();p=self.call('preview',self.spec);z=self.d/'delivery.zip';self.call('export',self.spec,p['confirmation'],z)
  with zipfile.ZipFile(z) as a:original={n:a.read(n) for n in a.namelist()}
  n='documents/MANIFEST.json'
  for mode in ('manifest','count'):
   payload=dict(original);m=json.loads(payload[n]);note=m['documents'][0]['notes'][0]
   if mode=='manifest':note['text']='x'*(3<<20)
   else:m['documents'][0]['notes']=[dict(note,id=i+1) for i in range(2049)]
   payload[n]=(json.dumps(m,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
   env=json.loads(payload['ENVELOPE.json'])
   for entry in env['documents']:
    if 'documents/'+entry['path']==n:entry['bytes']=len(payload[n]);entry['sha256']=hashlib.sha256(payload[n]).hexdigest()
   payload['ENVELOPE.json']=json.dumps(env,indent=2).encode()+b'\n'
   bad=self.d/f'limit-{mode}.zip'
   with zipfile.ZipFile(bad,'w',compression=zipfile.ZIP_DEFLATED) as a:
    for k,b in payload.items():a.writestr(k,b)
   err=self.call('verify-export',bad,self.pin(bad),ok=False)
   self.assertIn('manifest size limit' if mode=='manifest' else 'total note limit',err)
 def test_note_inventory_tamper_rejected(self):
  self.add();r=self.call('read','work',1);self.call('note','work',1,'overview',r['cells'][0]['sha256'],'one note')
  with sqlite3.connect(self.db) as c:c.execute("UPDATE notes SET body='modified'")
  self.selection();self.call('verify',ok=False);self.call('preview',self.spec,ok=False)
 def test_exact_diff_oracle_100_pairs(self):
  variants=[[],['a'],['b'],['c'],['a','b'],['b','a'],['a','c'],['b','c'],['a','b','c'],['c','b','a']]
  count=0
  for a,b in itertools.product(variants,repeat=2):
   old={'cells':[{'id':k,'sha256':k} for k in a]};new={'cells':[{'id':k,'sha256':k+'x'} for k in b]}
   r={x['cell']:x['changes'] for x in diff(old,new)}
   for k in set(a)|set(b):
    e=['added'] if k not in a else ['removed'] if k not in b else ['changed']+(['moved'] if a.index(k)!=b.index(k) else [])
    self.assertEqual(r[k],e)
   count+=1
  self.assertEqual(count,100)
if __name__=='__main__':unittest.main()
