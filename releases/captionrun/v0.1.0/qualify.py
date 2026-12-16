import hashlib,json,re,sys,tempfile,subprocess,wave,zipfile
from pathlib import Path
from voice import synthesize
d=Path(__file__).resolve().parent
def run(audio,out):return subprocess.run([sys.executable,'-B',str(d/'captionrun.py'),str(audio),str(out)],capture_output=True)
def dist(a,b):
 p=list(range(len(b)+1))
 for i,x in enumerate(a,1):
  n=[i]
  for j,y in enumerate(b,1):n.append(min(p[j]+1,n[-1]+1,p[j-1]+(x!=y)))
  p=n
 return p[-1]
def words(s):return re.findall('[a-z]+',s.lower())
rows=[]
with tempfile.TemporaryDirectory() as temp:
 t=Path(temp)
 for i,phrase in enumerate(json.loads((d/'frozen-prompts.json').read_bytes())):
  payload=synthesize(phrase);wav=t/f'{i}.wav';wav.write_bytes(payload);out=t/f'{i}.zip'
  r=run(wav,out);assert r.returncode==0,(r.stdout,r.stderr)
  with zipfile.ZipFile(out) as z:
   assert set(z.namelist())=={'transcript.json','captions.vtt','receipt.json'}
   receipt=json.loads(z.read('receipt.json'));assert receipt==json.loads(r.stdout)
   assert hashlib.sha256(payload).hexdigest()==receipt['audio_sha256']
   assert all(hashlib.sha256(z.read(k)).hexdigest()==v for k,v in receipt['members'].items())
   text=json.loads(z.read('transcript.json'))
   assert z.read('captions.vtt').startswith(b'WEBVTT') and b' --> ' in z.read('captions.vtt')
   tok=text['words'];assert all(0<=x['start_seconds']<x['end_seconds']<=text['duration_seconds'] for x in tok)
   assert all(a['end_seconds']<=b['start_seconds'] for a,b in zip(tok,tok[1:]))
   ref,got=words(phrase),words(text['text'])
   rows.append(dict(expected=phrase,recognized=text['text'],edits=dist(ref,got),ref_words=len(ref),caption_words=len(tok)))
  before=out.read_bytes();assert run(wav,out).returncode==2 and out.read_bytes()==before
 blank=t/'blank.wav'
 with wave.open(str(blank),'wb') as x:x.setparams((1,2,16000,0,'NONE','not compressed'));x.writeframes(b'\0'*32000)
 out=t/'never.zip';assert run(blank,out).returncode==2 and not out.exists()
 blank.write_bytes(b'invalid');assert run(blank,out).returncode==2 and not out.exists()
print(json.dumps(dict(rows=rows,total_word_edits=sum(r['edits'] for r in rows),reference_words=sum(r['ref_words'] for r in rows),blank_malformed_and_overwrite_passed=True),indent=2,sort_keys=True))
