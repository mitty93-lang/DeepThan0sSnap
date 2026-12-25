"""Native fictional PageFolio library and user-selected excerpt demonstration."""
import json,subprocess,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent
UP=ROOT/'upstream'
def call(script,*args):
 r=subprocess.run([sys.executable,'-B',str(script),*map(str,args)],capture_output=True,text=True,check=True)
 return json.loads(r.stdout)
def setup(d):
 d=Path(d);d.mkdir()
 sys.path.insert(0,str(UP))
 from fixtures import fixture
 files=fixture(d);db=d/'library.sqlite';imports=[]
 def parent(*a):return call(UP/'layout.py','--db',db,*a)
 for k in ('pdf','png','docx','pptx'):
  f=files[k];imports.append(parent('add',f,hashlib.sha256(f.read_bytes()).hexdigest(),k))
 exact=parent('search','Blue cell')[0]
 image=[x for x in parent('search','Winter Harbor','--channel','ocr')if x['title']=='png'][0]
 parent('note',exact['doc'],exact['section'],exact['region'],exact['region_sha256'],exact['start'],exact['end'],'Fictional private review note')
 result=parent('export',d/'parent.zip')
 if parent('verify-export',d/'parent.zip',result['sha256'])['status']!='verified':raise ValueError("native parent verification failed")
 fields='doc section section_sha256 region region_sha256 start end'.split()
 sel={'title':'Fictional local reading sheet','items':[{k:x[k]for k in fields}for x in (exact,image)]}
 selection=d/'selection.json';selection.write_text(json.dumps(sel,indent=2)+'\n')
 return result['sha256'],imports,selection
def run(d):
 pin,imports,sel=setup(d);d=Path(d);script=ROOT/'reading_packet.py'
 pre=call(script,'preview',d/'parent.zip',pin,sel)
 result=call(script,'export',d/'parent.zip',pin,sel,pre['confirmation'],d/'selected.zip')
 replay=call(script,'verify',d/'parent.zip',pin,sel,d/'selected.zip')
 if replay!=result:raise ValueError("selected replay mismatch")
 return {'native_imports':imports,'parent_sha256':pin,'selected_text':[x['text']for x in pre['selected']['items']],'selected_channels':[x['channel']for x in pre['selected']['items']],'packet':result}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))
