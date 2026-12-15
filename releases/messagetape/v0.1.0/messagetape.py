"""Translate a deliberately small text-only subset of saved chat requests."""
import argparse, hashlib, json, re, sys
from pathlib import Path

IDENT=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z')
LIMIT=4<<20
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def text(value):
    if not isinstance(value,str) or not value or len(value)>200000 or not value.strip():
        raise ValueError('expected nonempty bounded message text')
    value.encode('utf-8')
    return value
def model(value):
    if not isinstance(value,str) or not IDENT.fullmatch(value):
        raise ValueError('invalid explicit model ID')
    return value
def load(path):
    with path.open('rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('request exceeds size limit')
    return json.loads(b,object_pairs_hook=unique)
def normalized(source,obj):
    if not isinstance(obj,dict):
        raise ValueError('request must be an object')
    keys={'model','messages','max_tokens'}
    if source=='messages':keys.add('system')
    if set(obj)-keys or not {'model','messages','max_tokens'}<=set(obj):
        raise ValueError('unsupported or missing request controls')
    ident=model(obj['model'])
    limit=obj['max_tokens']
    if type(limit) is not int or not 1<=limit<=1000000:
        raise ValueError('expected bounded max_tokens')
    rows=obj['messages']
    if not isinstance(rows,list) or not 1<=len(rows)<=401:
        raise ValueError('expected bounded message list')
    system=None
    if source=='messages' and 'system' in obj:
        system=text(obj['system'])
    turns=[]
    for i,r in enumerate(rows):
        if not isinstance(r,dict) or set(r)!={'role','content'}:
            raise ValueError('unsupported message controls')
        role,body=r['role'],text(r['content'])
        if role=='system' and source=='chat' and i==0:
            system=body
            continue
        if role!=('user' if len(turns)%2==0 else 'assistant'):
            raise ValueError('turns must alternate from user; system is optional and leading only')
        turns.append(dict(role=role,content=body))
    if not turns or turns[-1]['role']!='user':
        raise ValueError('expected a trailing user turn')
    return dict(model=ident,system=system,max_tokens=limit,turns=turns)
def render(target,n,alias):
    turns=list(n['turns'])
    result=dict(model=model(alias),max_tokens=n['max_tokens'],messages=turns)
    if n['system'] is not None:
        if target=='chat':
            turns.insert(0,dict(role='system',content=n['system']))
        else:
            result['system']=n['system']
    return result
def canonical(n):
    d={k:v for k,v in n.items() if k!='model'}
    return json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',choices=('chat','messages'));p.add_argument('request',type=Path)
    p.add_argument('--target-model',required=True);p.add_argument('--receipt-only',action='store_true')
    a=p.parse_args()
    try:
        original=normalized(a.source,load(a.request)); target='messages' if a.source=='chat' else 'chat'
        output=render(target,original,a.target_model)
        restored=normalized(target,output);proof=canonical(original)
        if proof!=canonical(restored):
            raise ValueError('semantic round-trip mismatch')
        receipt=dict(source_format=a.source,destination_format=target,source_model=original['model'],target_model=restored['model'],
            max_tokens=restored['max_tokens'],turns=len(restored['turns']),has_system=original['system'] is not None,
            content_sha256=hashlib.sha256(proof).hexdigest())
        out=receipt if a.receipt_only else output
        sys.stdout.buffer.write((json.dumps(out,indent=2,ensure_ascii=False)+'\n').encode('utf-8'));return 0
    except (OSError,ValueError,RecursionError) as e:
        print(f'MessageTape: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
