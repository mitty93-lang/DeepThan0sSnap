# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,subprocess,sys,hashlib
from pathlib import Path
from fixtures import fixture
p=Path(__file__).parent;d=Path(sys.argv[1]);d.mkdir();fixture(d);db=d/'captions.sqlite'
def call(*args):
 r=subprocess.run([sys.executable,'-B',str(p/'caption_review.py'),'--db',str(db),*map(str,args)],capture_output=True,text=True,check=True);return json.loads(r.stdout)
src=d/'source.vtt';first=call('init','Fictional workshop','vtt',src,hashlib.sha256(src.read_bytes()).hexdigest(),d/'policy.json')
r=call('read')['current'];e={'base_revision':1,'base_sha256':r['sha256'],'cues':r['cues']};e['cues'][0]['end_ms']=1600;edit=d/'edit.json';edit.write_text(json.dumps(e))
v=call('preview',edit);second=call('approve',edit,v['confirmation']);delivery=call('delivery-preview');z=d/'delivery.zip';x=call('export',delivery['confirmation'],z);check=call('verify-export',z,x['sha256'])
print(json.dumps({'initial_ready':first['audit']['ready'],'final_ready':second['audit']['ready'],'revision':second['revision'],'delivery':x,'verify':check,'workspace':call('verify')},indent=2))
