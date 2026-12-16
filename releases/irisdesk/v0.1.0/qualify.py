import json,subprocess,sys
from pathlib import Path
import irisdesk
d=Path(__file__).resolve().parent
def invoke(*a):
 return subprocess.run([sys.executable,'-B',str(d/'irisdesk.py'),*map(str,a)],capture_output=True)
checks=(('train','iris.data','weights.json'),('evaluate','iris.data','evaluation.json'),('predict','weights.json','example.json','example-results.json'))
for mode,*files,out in checks:
 x=invoke(mode,*(d/f for f in files));assert x.returncode==0 and x.stdout==(d/out).read_bytes()
bad=invoke('predict',d/'weights.json',d/'invalid.json');assert bad.returncode==2 and not bad.stdout
m,data=irisdesk.train(d/'iris.data');test=set(m['holdout_indexes']);a={tuple(x) for i,(x,y) in enumerate(data) if i in test};b={tuple(x) for i,(x,y) in enumerate(data) if i not in test}
assert not a&b and len(data)==150
ev=json.loads((d/'evaluation.json').read_bytes());assert ev['correct']>ev['baseline_correct']
print(ev['correct'],ev['held_out'],ev['baseline_correct'])
