import json,re,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
d=Path(__file__).resolve().parent
def cli(p,fail=False):
 r=subprocess.run([sys.executable,'-B',str(d/'turnread.py'),str(p)],capture_output=True)
 if fail:
  assert r.returncode==2 and not r.stdout
  return
 assert r.returncode==0,r.stderr
 return json.loads(r.stdout)
def norm(x):return re.findall('[A-Z]+',x.upper())
cases=json.loads((d/'fixtures/plan.json').read_bytes())
rows=[]
for c in cases:
 r=cli(d/'fixtures'/c['file'])
 assert r['source_sha256']==c['sha']
 assert r['rotation']==(-c['rotation'])%360 and norm(c['expected'])==norm(r['text']),(c,r)
 rows.append(dict(case=c['file'],rotation=r['rotation'],baseline_correct=norm(c['expected'])==norm(r['attempts'][0]['text']),actual=r))
with tempfile.TemporaryDirectory() as w:
 q=Path(w)/'blank.png';Image.new('L',(640,400),255).save(q)
 assert cli(q)['status']=='review' and cli(q)['text'] is None
 q.write_bytes(b'not a raster');cli(q,fail=True)
print(json.dumps(dict(cases=rows,baseline_correct=sum(x['baseline_correct'] for x in rows),correct=len(rows),negatives=2),indent=2,sort_keys=True))
