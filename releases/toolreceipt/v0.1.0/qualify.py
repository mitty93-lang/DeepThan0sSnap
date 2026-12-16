import json,subprocess,sys,tempfile,hashlib
from pathlib import Path
d=Path(__file__).resolve().parent
def run(p):return subprocess.run([sys.executable,'-B',str(d/'toolreceipt.py'),str(p)],capture_output=True)
f=d/'example.json'; r=run(f);a=json.loads(r.stdout)
assert r.returncode==0 and a['input_sha256']==hashlib.sha256(f.read_bytes()).hexdigest()
assert a['pairs']==[dict(id='toolu_b',call=[2,3],result=[3,1],outcome='reported_error'),dict(id='toolu_a',call=[2,2],result=[3,2],outcome='reported_result')]
assert all(x not in r.stdout for x in [b'November',b'library_lookup',b'garden-guide'])
with tempfile.TemporaryDirectory() as w:
 p=Path(w)/'changed.json'
 def altered(fn,code):
  x=json.loads(f.read_bytes());fn(x);p.write_text(json.dumps(x));q=run(p);assert q.returncode==code,(q.stdout,q.stderr);return q
 assert len(json.loads(altered(lambda x:x.__delitem__(slice(2,None)),1).stdout)['unresolved'])==2
 for fn in [
  lambda x:x[2]['content'][0].update(tool_use_id='unknown'),
  lambda x:x[2]['content'][1].update(tool_use_id='toolu_b'),
  lambda x:x[2]['content'].reverse(),
  lambda x:x[2]['content'].pop(0),
  lambda x:x[1]['content'][2].update(id='toolu_a')]:
  assert not altered(fn,2).stdout
assert r.stdout==(d/'receipt.json').read_bytes()
print('2 exact reverse-order pairs, 2 unresolved, 5 rejected malformed transcripts; no tool payload reproduced.')
