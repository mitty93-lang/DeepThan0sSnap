"""Reassemble and review structured calls in a saved local SSE capture."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

LIMIT=8<<20
MAX_CALLS=128
MAX_ARGUMENTS=1<<20
NAME=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
IDENT=re.compile(r'[A-Za-z0-9_-]{1,256}\Z')

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError('duplicate JSON key')
        result[k]=v
    return result

def reject_constant(value):
    raise ValueError('non-finite JSON number')

def parse(value):
    return json.loads(value,object_pairs_hook=unique,parse_constant=reject_constant)

def events(body):
    data=[]
    for line in body.replace('\r\n','\n').replace('\r','\n').split('\n'):
        if line=='':
            if data:
                yield '\n'.join(data)
                data.clear()
            continue
        if line.startswith(':'):
            continue
        field,_,value=line.partition(':')
        if field=='data':
            data.append(value[1:] if value.startswith(' ') else value)
    if data:
        raise ValueError('unterminated SSE event')

def number(v,maximum):
    if type(v) is not int or not 0<=v<maximum:
        raise ValueError('invalid choice or tool index')
    return v

def stable(tool,key,v,regex):
    if v is None:
        return
    if not isinstance(v,str) or not regex.fullmatch(v):
        raise ValueError(f'invalid {key}')
    if tool.setdefault(key,v)!=v:
        raise ValueError(f'inconsistent {key}')

def assemble(raw,include):
    identity=None
    choices={}
    terminal=False
    count=0
    for event in events(raw.decode('utf-8-sig')):
        count+=1
        if terminal:
            raise ValueError('data after terminal event')
        if event=='[DONE]':
            terminal=True
            continue
        obj=parse(event)
        if not isinstance(obj,dict) or obj.get('object')!='chat.completion.chunk' or not isinstance(obj.get('choices'),list):
            raise ValueError('not an eligible Chat Completions delta')
        token=obj.get('id')
        if not isinstance(token,str) or not IDENT.fullmatch(token):
            raise ValueError('missing or invalid capture ID')
        if identity is None:
            identity=token
        elif identity!=token:
            raise ValueError('mixed capture IDs')
        for row in obj['choices']:
            if not isinstance(row,dict) or not isinstance(row.get('delta'),dict):
                raise ValueError('invalid choice')
            choice=number(row.get('index'),32)
            state=choices.setdefault(choice,{'tools':{},'finish':None})
            if state['finish'] is not None:
                raise ValueError('delta after choice completion')
            delta=row['delta']
            if 'function_call' in delta:
                raise ValueError('legacy function call is unsupported')
            calls=delta.get('tool_calls') or []
            if not isinstance(calls,list) or len(calls)>MAX_CALLS:
                raise ValueError('invalid tool_calls array')
            seen=set()
            for member in calls:
                if not isinstance(member,dict):
                    raise ValueError('invalid call')
                idx=number(member.get('index'),MAX_CALLS)
                if idx in seen:
                    raise ValueError('repeated call index within the same choice delta')
                seen.add(idx)
                tool=state['tools'].setdefault(idx,{'chunks':[],'length':0})
                stable(tool,'id',member.get('id'),IDENT)
                if member.get('type') not in (None,'function'):
                    raise ValueError('not a function call')
                if member.get('type')=='function':
                    tool['type']='function'
                fn=member.get('function') or {}
                if not isinstance(fn,dict):
                    raise ValueError('invalid function declaration')
                stable(tool,'name',fn.get('name'),NAME)
                a=fn.get('arguments')
                if a is not None:
                    if not isinstance(a,str):
                        raise ValueError('argument fragment must be text')
                    tool['length']+=len(a.encode('utf-8'))
                    if tool['length']>MAX_ARGUMENTS:
                        raise ValueError('argument payload exceeds 1 MiB')
                    tool['chunks'].append(a)
            finish=row.get('finish_reason')
            if finish is not None:
                if finish not in ('tool_calls','stop') or bool(state['tools'])!=(finish=='tool_calls'):
                    raise ValueError('unsupported or incomplete choice finish')
                state['finish']=finish
    if not terminal or not choices or any(v['finish'] is None for v in choices.values()):
        raise ValueError('capture incomplete')
    receipt=[]
    ids=set()
    for ci,v in sorted(choices.items()):
        if sorted(v['tools'])!=list(range(len(v['tools']))):
            raise ValueError('noncontiguous call indices')
        for ti,t in sorted(v['tools'].items()):
            if not {'id','name','type'}<=t.keys() or t['id'] in ids:
                raise ValueError('missing or duplicate completed call identity')
            ids.add(t['id'])
            payload=''.join(t['chunks'])
            parsed=parse(payload)
            if not isinstance(parsed,dict):
                raise ValueError('arguments must be one JSON object')
            record=dict(choice=ci,tool=ti,id=t['id'],name=t['name'],argument_sha256=hashlib.sha256(payload.encode()).hexdigest(),argument_bytes=t['length'])
            if include:
                record['arguments']=parsed
            receipt.append(record)
    if not receipt:
        raise ValueError('capture contains no structured calls')
    return dict(capture_sha256=hashlib.sha256(raw).hexdigest(),events=count,calls=receipt)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture',type=Path)
    p.add_argument('--include-arguments',action='store_true')
    args=p.parse_args()
    try:
        with args.capture.open('rb') as f:
            raw=f.read(LIMIT+1)
        if len(raw)>LIMIT:
            raise ValueError('capture exceeds 8 MiB')
        print(json.dumps(assemble(raw,args.include_arguments),indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,RecursionError) as err:
        print(f'CallSplice: {err}',file=sys.stderr)
        return 2
if __name__=='__main__':
    raise SystemExit(main())
