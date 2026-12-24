# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,hashlib
from pathlib import Path
from fixtures import fixture
root=Path(__file__).parent;d=Path(sys.argv[1]);d.mkdir();db=d/'work.sqlite'
def call(*args):
 p=subprocess.run([sys.executable,'-B',str(root/'notebook_review.py'),'--db',str(db),*map(str,args)],capture_output=True,text=True,check=True);return json.loads(p.stdout)
call('init')
for rev,ids in [(1,['overview','steps']),(2,['steps','overview','new'])]:
 f=fixture(d/f'v{rev}.ipynb',rev);call('add','work',rev,'Workshop',f,hashlib.sha256(f.read_bytes()).hexdigest(),*ids)
r=call('read','work',1);call('note','work',1,'overview',r['cells'][0]['sha256'],'public review note')
spec=d/'selection.json';spec.write_text(json.dumps([{'name':'work','revision':1,'cells':['overview','steps'],'include_notes':True}]))
p=call('preview',spec);out=d/'review.zip';x=call('export',spec,p['confirmation'],out);v=call('verify-export',out,x['sha256']);assert v['status']=='verified'
print(json.dumps({'comparison':call('compare','work',1,2),'search_hits':len(call('search','harbor')),'workspace':call('verify'),'handoff':x,'verified':v},indent=2))
