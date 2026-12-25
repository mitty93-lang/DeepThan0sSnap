"""Real native synthetic PDF/PNG/DOCX/PPTX concordance demonstration."""
import json,sys
from pathlib import Path
import native_demo as nd,reading_packet as p
ROOT=Path(__file__).resolve().parent
def setup(d):
 d=Path(d);pin,imports,_=nd.setup(d);record=p.parent_record(d/'parent.zip',pin)
 docs={s['title']:s['doc']for s in record['sections']}
 req={'title':'Fictional classroom evidence matrix','documents':[docs[k]for k in ('pdf','png','docx','pptx')],'phrases':['Winter Harbor','Blue cell','First slide','Not present'],'channels':['embedded','ocr']}
 (d/'query.json').write_bytes(p.enc(req));return pin,req
def run(d):
 d=Path(d);pin,req=setup(d);script=ROOT/'concordance.py';args=(d/'parent.zip',pin,d/'query.json')
 pre=nd.call(script,'preview',*args);out=nd.call(script,'export',*args,pre['confirmation'],d/'concordance.zip')
 if out!=nd.call(script,'verify',*args,d/'concordance.zip'):raise ValueError('replay mismatch')
 return {'parent_sha256':pin,'columns':pre['matrix']['documents'],'cells':[{k:c[k]for k in ('doc','phrase','count','status')}for c in pre['matrix']['cells']],'packet':out}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),indent=2))
