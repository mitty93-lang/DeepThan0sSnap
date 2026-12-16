import json,sys,tempfile,subprocess
from pathlib import Path
D=Path(__file__).resolve().parent
def call(*a):return subprocess.run([sys.executable,'-B',str(D/'batch.py'),*map(str,a)],capture_output=True)
w=D/'weights.json'; pin=(D/'WEIGHTS-SHA256').read_text().strip(); f=D/'portable.csv'
r=call(w,pin,f);assert r.returncode==0 and r.stdout==(D/'portable-results.json').read_bytes()
rows=json.loads(r.stdout)['rows'];assert [x['label'] for x in rows]==['Iris-setosa','Iris-virginica',None]
assert rows[-1]['status']=='review_out_of_training_range'
with tempfile.TemporaryDirectory() as d:
 p=Path(d)
 bogus=p/'weights';bogus.write_bytes(w.read_bytes()+b'\n')
 q=p/'batch';head=f.read_text().splitlines()[0]
 negatives=[(bogus,pin,f),(w,'0'*64,f)]
 q.write_text(head+'\nsame,5.1,3.5,1.4,0.2\nsame,5.1,3.5,1.4,0.2\n'); negatives.append((w,pin,q))
 for args in negatives:
  x=call(*args);assert x.returncode==2 and not x.stdout
 q.write_text(head+'\nunits,NaN,3.5,1.4,0.2\n');x=call(w,pin,q);assert x.returncode==2 and not x.stdout
 print('2 predictions, 1 withheld, 4 negative cases')
