# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib,itertools,json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from fixtures import fixture
from caption_review import audit
P=Path(__file__).parent
class Native(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name);self.db=self.d/'review.db';self.p=fixture(self.d);self.edit=self.d/'edit.json'
 def tearDown(self):self.tmp.cleanup()
 def call(self,*args,ok=True):
  r=subprocess.run([sys.executable,'-B',str(P/'caption_review.py'),'--db',str(self.db),*map(str,args)],capture_output=True,text=True,timeout=15)
  self.assertEqual(r.returncode,0 if ok else 2,r.stderr);self.assertIn('Adam Joseph Rivers',r.stderr);return json.loads(r.stdout) if ok else r.stderr
 def pin(self,p):return hashlib.sha256(p.read_bytes()).hexdigest()
 def init(self,kind='vtt'):
  f=self.d/('source.vtt' if kind=='vtt' else 'words.json')
  return self.call('init','Fictional workshop',kind,f,self.pin(f),self.d/'policy.json')
 def revise(self):
  r=self.call('read')['current'];x={'base_revision':r['revision'],'base_sha256':r['sha256'],'cues':r['cues']};x['cues'][0]['end_ms']=1600
  self.edit.write_text(json.dumps(x));p=self.call('preview',self.edit);return p
 def ready(self):
  self.init();p=self.revise();self.call('approve',self.edit,p['confirmation']);return self.call('delivery-preview')
 def test_initial_hold_review_and_release(self):
  self.assertFalse(self.init()['audit']['ready']);p=self.call('delivery-preview');self.call('export',p['confirmation'],self.d/'held.zip',ok=False)
  v=self.revise();self.assertTrue(v['preview']['audit']['ready']);self.assertEqual(self.call('read')['current']['revision'],1)
  self.call('approve',self.edit,v['confirmation']);d=self.call('delivery-preview');z=self.d/'final.zip';x=self.call('export',d['confirmation'],z);self.assertEqual(x['sha256'],self.pin(z));self.assertEqual(self.call('verify-export',z,x['sha256'])['revision'],2)
  self.assertEqual([x['ready'] for x in self.call('history')],[False,True]);self.assertEqual(self.call('verify')['revisions'],2)
  with zipfile.ZipFile(z) as a:
   self.assertIn(b'&lt;literal&gt;',a.read('captions.vtt'));self.assertIn(b'00:00:00,000 --> 00:00:01,600',a.read('captions.srt'))
 def test_actual_word_time_import(self):
  self.assertTrue(self.init('words')['audit']['ready']);r=self.call('read')['current'];self.assertEqual(len(r['cues']),2);self.assertEqual(r['cues'][0]['start_ms'],0);self.assertEqual(r['cues'][0]['end_ms'],1600)
 def test_stale_approval_and_delivery(self):
  d=self.init();p=self.revise();initial=self.call('delivery-preview');self.call('approve',self.edit,'0'*64,ok=False);self.call('approve',self.edit,p['confirmation']);self.call('approve',self.edit,p['confirmation'],ok=False);self.call('export',initial['confirmation'],self.d/'stale.zip',ok=False)
 def test_deterministic_delivery_no_overwrite(self):
  p=self.ready();z=self.d/'a.zip';z2=self.d/'b.zip';self.call('export',p['confirmation'],z);self.call('export',p['confirmation'],z2);self.assertEqual(z.read_bytes(),z2.read_bytes());self.call('export',p['confirmation'],z,ok=False)
 def test_wrong_pin_and_markup_refused(self):
  f=self.d/'source.vtt';self.call('init','title','vtt',f,'0'*64,self.d/'policy.json',ok=False)
  f.write_text('WEBVTT\n\n1\n00:00:00.000 --> 00:00:02.000\n<bad>\n\n')
  self.call('init','title','vtt',f,self.pin(f),self.d/'policy.json',ok=False)
  self.assertFalse(self.db.exists())
 def test_overlapping_and_outside_extent_hold(self):
  self.init();p=self.revise();x=json.loads(self.edit.read_text());x['cues'][1]['start_ms']=1000;x['cues'][1]['end_ms']=8000;self.edit.write_text(json.dumps(x))
  v=self.call('preview',self.edit);flags=v['preview']['audit']['cues'][1]['flags'];self.assertIn('overlap_or_out_of_order',flags);self.assertIn('past_declared_extent',flags);self.call('approve',self.edit,v['confirmation']);d=self.call('delivery-preview');self.call('export',d['confirmation'],self.d/'bad.zip',ok=False)
 def test_inventory_old_revision_deletion(self):
  p=self.ready()
  with sqlite3.connect(self.db) as c:c.execute('DELETE FROM revisions WHERE number=2')
  self.call('verify',ok=False);self.call('read',ok=False);self.call('export',p['confirmation'],self.d/'bad.zip',ok=False)
 def test_inventory_old_revision_rehash(self):
  self.ready()
  with sqlite3.connect(self.db) as c:
   b=c.execute('SELECT body FROM revisions WHERE number=1').fetchone()[0];r=json.loads(b);r['cues'][0]['lines']=['changed history'];b=(json.dumps(r,ensure_ascii=True,sort_keys=True,separators=(',',':'))+'\n').encode();c.execute('UPDATE revisions SET body=?,pin=? WHERE number=1',(b,hashlib.sha256(b).hexdigest()))
  self.call('verify',ok=False)
 def test_rehashed_manifest_or_caption_mismatch(self):
  p=self.ready();z=self.d/'a.zip';x=self.call('export',p['confirmation'],z)
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  payload['captions.vtt']=payload['captions.vtt'].replace(b'Workshop',b'Altered')
  payload['SHA256SUMS']=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in sorted(payload.items()) if n!='SHA256SUMS').encode()
  bad=self.d/'bad.zip'
  with zipfile.ZipFile(bad,'w') as a:
   for n,b in payload.items():a.writestr(n,b)
  self.call('verify-export',bad,self.pin(bad),ok=False)
 def test_duplicate_cue_and_boolean_time_held(self):
  self.init();p=self.revise();x=json.loads(self.edit.read_text());x['cues'][1]['id']=x['cues'][0]['id'];self.edit.write_text(json.dumps(x));self.call('preview',self.edit,ok=False)
  x['cues'][1]['id']='cue-2';x['cues'][0]['start_ms']=True;self.edit.write_text(json.dumps(x));self.call('preview',self.edit,ok=False)
 def test_ffprobe_native_subtitle_packet_times(self):
  p=self.ready();z=self.d/'final.zip';self.call('export',p['confirmation'],z)
  with zipfile.ZipFile(z) as a:
   for filename in ('captions.vtt','captions.srt'):
    f=self.d/filename;f.write_bytes(a.read(filename))
    r=subprocess.run(['ffprobe','-v','error','-select_streams','s:0','-show_entries','packet=pts_time,duration_time','-of','json',str(f)],capture_output=True,text=True,check=True)
    packets=json.loads(r.stdout)['packets'];self.assertEqual([(x['pts_time'],x['duration_time']) for x in packets],[('0.000000','1.600000'),('2.000000','1.500000')])
 def test_rehashed_forged_audit_type_rejected(self):
  p=self.ready();z=self.d/'final.zip';self.call('export',p['confirmation'],z)
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  body=json.loads(payload['receipt.json']);body['audit']['ready']=1
  payload['receipt.json']=(json.dumps(body,sort_keys=True,ensure_ascii=True,separators=(',',':'))+'\n').encode()
  payload['SHA256SUMS']=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in sorted(payload.items()) if n!='SHA256SUMS').encode()
  bad=self.d/'forged.zip'
  with zipfile.ZipFile(bad,'w') as a:
   for n,b in payload.items():a.writestr(n,b)
  self.call('verify-export',bad,self.pin(bad),ok=False)
 def test_rehashed_symlink_special_and_directory_refused(self):
  p=self.ready();z=self.d/'final.zip';self.call('export',p['confirmation'],z)
  with zipfile.ZipFile(z) as a:payload={n:a.read(n) for n in a.namelist()}
  for mode in (0o120777,0o010644,0o040755):
   bad=self.d/f'mode-{mode}.zip'
   with zipfile.ZipFile(bad,'w') as a:
    for n,b in sorted(payload.items()):
     info=zipfile.ZipInfo(n,(2026,12,24,0,0,0));info.create_system=3
     info.external_attr=(mode if n=='captions.vtt' else 0o100644)<<16
     a.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
   self.assertIn('regular unencrypted',self.call('verify-export',bad,self.pin(bad),ok=False))
 def test_rehashed_trailer_comment_and_prepend_refused(self):
  p=self.ready();z=self.d/'final.zip';self.call('export',p['confirmation'],z);raw=z.read_bytes()
  for name,changed in [('trailer',raw+b'opaque trailer'),('prepend',b'opaque prefix'+raw)]:
   bad=self.d/(name+'.zip');bad.write_bytes(changed)
   self.assertIn('noncanonical archive transport',self.call('verify-export',bad,self.pin(bad),ok=False))
  bad=self.d/'comment.zip';bad.write_bytes(raw)
  with zipfile.ZipFile(bad,'a') as a:a.comment=b'opaque archive comment'
  self.assertIn('regular unencrypted',self.call('verify-export',bad,self.pin(bad),ok=False))
 def test_independent_integer_audit_36_cases(self):
  count=0
  for a,t,n in itertools.product([0,2000,6500],[500,1000,5000],[1,20,33,100]):
   x={'id':'cue-1','start_ms':a,'end_ms':a+t,'lines':['x'*n]}
   flags=[]
   if a+t>7000:flags.append('past_declared_extent')
   if t<1000:flags.append('too_short')
   if t>4000:flags.append('too_long')
   if n*1000>25*t:flags.append('reading_rate')
   if n>32:flags.append('line_length')
   self.assertEqual(audit(self.p,[x])['cues'][0]['flags'],flags);count+=1
  self.assertEqual(count,36)
if __name__=='__main__':unittest.main()
