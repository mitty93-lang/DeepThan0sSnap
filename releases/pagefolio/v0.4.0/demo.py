# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,sys,subprocess,hashlib
from pathlib import Path
from fixtures import fixture
P=Path(__file__).resolve().parent
d=Path(sys.argv[1]);d.mkdir()
db=d/'library.sqlite'
def call(*args):
 r=subprocess.run([sys.executable,'-B',str(P/'layout.py'),'--db',str(db),*map(str,args)],capture_output=True,text=True,check=True)
 return json.loads(r.stdout)
files=fixture(d);imports=[]
for k in ('pdf','png','docx','pptx'):
 f=files[k];imports.append(call('add',f,hashlib.sha256(f.read_bytes()).hexdigest(),k))
x=call('search','Blue cell')[0]
call('note',x['doc'],x['section'],x['region'],x['region_sha256'],x['start'],x['end'],'Fictional classroom review')
r=call('export',d/'review.zip');assert call('verify-export',d/'review.zip',r['sha256'])['status']=='verified'
print(json.dumps({'imports':imports,'ocr_hits':len(call('search','Winter Harbor','--channel','ocr')),'export':r},indent=2))
