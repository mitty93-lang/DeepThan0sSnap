"""Probe the exact integration with a separately frozen, original set."""
import argparse,hashlib,json,re,statistics
from pathlib import Path
import visionharbor as v
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for x in ('runtime','model','projector'):p.add_argument('--'+x,required=True,type=Path)
 a=p.parse_args(); base=Path(__file__).resolve().parent/'breadth'
 plan=(base/'plan.json').read_bytes()
 assert hashlib.sha256(plan).hexdigest()==(base/'PLAN-SHA256.txt').read_text().split()[0]
 cases=json.loads(plan); rows=[]; words=dict(one='1',two='2',three='3',four='4')
 with v.backend.runtime(a.runtime.resolve(),a.model.resolve(),a.projector.resolve(),3) as (port,key):
  for c in cases:
   result=v.ask(port,key,(base/c['file']).read_bytes(),c['sha256'],c['question'])
   ans=re.fullmatch(r'[\s\"\x27]*([A-Za-z0-9]+)[.!\"\x27\s]*',result['answer'])
   token=ans[1].casefold() if ans else None
   if c['kind']=='count':token=words.get(token,token)
   rows.append(dict(id=c['id'],kind=c['kind'],expected=c['expected'],correct=token==c['expected'].lower() and result['finish']=='stop',**result))
 print(json.dumps({'tested':len(rows),'exact':sum(r['correct'] for r in rows),'groups':{k:sum(r['correct'] for r in rows if r['kind']==k) for k in ('shape','count','text')},'rows':rows},indent=2))
if __name__=='__main__': main()
