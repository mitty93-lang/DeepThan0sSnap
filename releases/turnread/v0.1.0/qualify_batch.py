import json,subprocess,sys,tempfile
from pathlib import Path
from PIL import Image
d=Path(__file__).resolve().parent
p=[d/f'fixtures/original-{i}.png' for i in range(4)]
def run(*cases):return subprocess.run([sys.executable,'-B',str(d/'turnpack.py'),*map(str,cases)],capture_output=True)
with tempfile.TemporaryDirectory() as w:
 bad=Path(w)/'bad.png';bad.write_bytes(b'invalid')
 blank=Path(w)/'empty.png';Image.new('L',(640,400),255).save(blank)
 x=run(p[0],bad,p[1],blank,p[3]);rows=json.loads(x.stdout)['pages']
 assert x.returncode==1 and [i['status'] for i in rows]==['read','invalid','read','review','read']
 assert [r['page'] for r in rows]==list(range(1,6))
 assert [r['rotation'] for r in rows if r['status']=='read']==[0,270,90]
 dup=run(p[0],p[0]);assert dup.returncode==2 and not dup.stdout
 recovered=run(*p);assert recovered.returncode==0 and json.loads(recovered.stdout)['complete']
print(json.dumps(dict(order=[r['status'] for r in rows],rotation=[r['rotation'] for r in rows if r['status']=='read'],complete_recovery=True,duplicate_rejected=True),sort_keys=True))
