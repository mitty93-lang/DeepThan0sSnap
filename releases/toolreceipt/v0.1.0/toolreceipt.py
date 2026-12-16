"""Audit saved client tool-use/result lineage without executing anything."""
import argparse,hashlib,json,re,sys
from pathlib import Path
LIMIT=1_000_000
IDENT=re.compile(r'[A-Za-z0-9_-]{1,96}\Z')
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise ValueError('duplicate JSON key')
  d[k]=v
 return d
def ident(x):
 if not isinstance(x,str) or not IDENT.fullmatch(x):raise ValueError('invalid call identifier')
 return x
def audit(obj):
 if not isinstance(obj,list) or not 1<=len(obj)<=256:raise ValueError('expected 1–256 saved messages')
 seen=set();pending={};results=[]
 for mi,message in enumerate(obj,1):
  role=message['role'];content=message['content']
  if role not in ('assistant','user') or not isinstance(content,list) or len(content)>128:raise ValueError('unsupported saved message layout')
  if pending and role!='user':raise ValueError('tool results must immediately follow assistant calls')
  seen_text=False
  for bi,b in enumerate(content,1):
   kind=b['type'];at=[mi,bi]
   if kind=='text':
    if not isinstance(b['text'],str):raise ValueError('invalid text block')
    seen_text=True
   elif kind=='tool_use':
    if role!='assistant' or len(seen)>=256:raise ValueError('invalid call role or count')
    call=ident(b['id'])
    if call in seen or not isinstance(b['input'],dict) or not isinstance(b['name'],str):raise ValueError('duplicate or malformed call')
    seen.add(call);pending[call]=at
   elif kind=='tool_result':
    if role!='user' or seen_text:raise ValueError('tool results must precede user text')
    call=ident(b['tool_use_id'])
    if call not in pending:raise ValueError('unknown or already resolved call')
    err=b.get('is_error',False)
    if not isinstance(err,bool):raise ValueError('invalid is_error')
    payload=b.get('content','')
    if not isinstance(payload,(str,list)):raise ValueError('invalid result content')
    results.append(dict(id=call,call=pending.pop(call),result=at,outcome='reported_error' if err else 'reported_result'))
   else:raise ValueError('unsupported content block')
  if role=='user' and pending:raise ValueError('missing results in immediately following message')
 if pending:return dict(status='incomplete',pairs=results,unresolved=[dict(id=k,call=v) for k,v in pending.items()])
 return dict(status='matched',pairs=results,unresolved=[])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('messages',type=Path);a=p.parse_args()
 with a.messages.open('rb') as f:b=f.read(LIMIT+1)
 if len(b)>LIMIT:raise ValueError('input exceeds 1 MB')
 result=audit(json.loads(b,object_pairs_hook=unique));result['input_sha256']=hashlib.sha256(b).hexdigest()
 print(json.dumps(result,sort_keys=True,indent=2))
 return 0 if result['status']=='matched' else 1
if __name__=='__main__':
 try:raise SystemExit(main())
 except (OSError,ValueError,KeyError,TypeError,IndexError,RecursionError) as e:print(f'ToolReceipt: {e}',file=sys.stderr);raise SystemExit(2)
