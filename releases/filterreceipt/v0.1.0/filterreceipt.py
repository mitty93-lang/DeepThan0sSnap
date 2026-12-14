"""Classify local Microsoft Foundry nonstreaming filter metadata without exposing text."""
import argparse,hashlib,json,sys
from pathlib import Path
CATS=('hate','sexual','violence','self_harm','protected_material_text','protected_material_code')
def unique(items):
 d={}
 for k,v in items:
  if k in d:raise ValueError('duplicate JSON key')
  d[k]=v
 return d
def annotations(x):
 if x is None:return dict(state='unreported',categories=[])
 if not isinstance(x,dict):raise ValueError('bad annotations')
 if 'error' in x:return dict(state='unavailable',categories=[])
 rows=[]
 for cat in CATS:
  if cat not in x:continue
  v=x[cat]
  if not isinstance(v,dict) or type(v.get('filtered')) is not bool:raise ValueError('bad category')
  s=v.get('severity')
  if s is not None and s not in ('safe','low','medium','high'):raise ValueError('bad severity')
  rows.append(dict(category=cat,severity=s,filtered=v['filtered']))
 state='blocked' if any(r['filtered'] for r in rows) else 'reported_no_block' if rows else 'unreported'
 return dict(state=state,categories=rows)
def rows(a,index):
 if not isinstance(a,list) or len(a)>128:raise ValueError('invalid annotation list')
 for k,x in enumerate(a):
  if not isinstance(x,dict) or type(x.get(index))is not int or x[index]!=k:raise ValueError('expected ordered index')
  yield k,x
def check(r):
 if not isinstance(r,dict) or set(r)!={'http_status','body'} or type(r['http_status'])is not int or not 100<=r['http_status']<=599 or not isinstance(r['body'],dict):
  raise ValueError('expected http status and body')
 s,b=r['http_status'],r['body']
 p=[];c=[];e=b.get('error')
 if e is not None:
  if not isinstance(e,dict) or not isinstance(e.get('code'),str) or 200<=s<300:raise ValueError('bad error body')
  outcome='prompt_blocked' if s==400 and e['code']=='content_filter' else 'other_service_error'
 else:
  if not 200<=s<300:raise ValueError('non-success without error body')
  p=[dict(index=i,**annotations(x.get('content_filter_results'))) for i,x in rows(b.get('prompt_filter_results',[]),'prompt_index')]
  choices=b.get('choices')
  if not isinstance(choices,list) or not 1<=len(choices)<=32:raise ValueError('invalid choice count')
  for i,x in rows(choices,'index'):
   f=x.get('finish_reason')
   if f not in ('stop','length','tool_calls','function_call','content_filter'):raise ValueError('bad finish reason')
   c.append(dict(index=i,finish_reason=f,**annotations(x.get('content_filter_results'))))
  states={x['state']for x in p+c}
  if 'blocked'in states or any(x['finish_reason']=='content_filter'for x in c):outcome='content_filter_interruption'
  elif not p or states&{'unreported','unavailable'}:outcome='incomplete_filter_evidence'
  else:outcome='filter_metadata_reviewed'
 return dict(schema='deepthan0ssnap.filter-receipt.v1',http_status=s,decision=outcome,prompt_filters=p,choice_filters=c)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);a=p.parse_args()
 try:
  with a.capture.open('rb')as f:raw=f.read((2<<20)+1)
  if len(raw)>2<<20:raise ValueError('input exceeds 2 MiB')
  r=check(json.loads(raw.decode(),object_pairs_hook=unique));r['input_sha256']=hashlib.sha256(raw).hexdigest()
 except (OSError,ValueError,RecursionError) as e:
  print(f'Capture rejected: {e}',file=sys.stderr);return 2
 print(json.dumps(r,sort_keys=True,indent=2));return int(r['decision']!='filter_metadata_reviewed')
if __name__=='__main__':sys.exit(main())
