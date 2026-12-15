"""Recover one exact text conversation branch from a local saved mapping."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

MAX_BYTES = 16 << 20
MAX_NODES = 100000

def unique(items):
    data={}
    for key,value in items:
        if key in data:
            raise ValueError('duplicate JSON key')
        data[key]=value
    return data

def recover(saved,tip):
    if not isinstance(saved,dict) or not isinstance(saved.get('mapping'),dict):
        raise ValueError('expected a conversation object with a mapping')
    mapping=saved['mapping']
    if len(mapping)>MAX_NODES:
        raise ValueError('too many conversation nodes')
    tip=saved.get('current_node') if tip is None else tip
    if not isinstance(tip,str) or not tip:
        raise ValueError('missing branch tip')
    cursor=tip
    visited=set()
    messages=[]
    while cursor is not None:
        if not isinstance(cursor,str) or not cursor or cursor not in mapping or cursor in visited:
            raise ValueError('missing, malformed or cyclic branch ancestry')
        visited.add(cursor)
        node=mapping[cursor]
        if not isinstance(node,dict) or 'parent' not in node or 'message' not in node or node.get('id',cursor)!=cursor:
            raise ValueError('invalid node record on selected branch')
        msg=node['message']
        if msg is not None:
            if not isinstance(msg,dict) or not isinstance(msg.get('author'),dict) or not isinstance(msg.get('content'),dict):
                raise ValueError('invalid message on selected branch')
            role=msg['author'].get('role')
            content=msg['content']
            if role in ('user','assistant'):
                parts=content.get('parts')
                if content.get('content_type')!='text' or not isinstance(parts,list) or any(not isinstance(p,str) for p in parts):
                    raise ValueError('non-text visible message on selected branch')
                messages.append(dict(node=cursor,role=role,text='\n'.join(parts)))
            elif role not in ('system','tool','developer','function'):
                raise ValueError('unrecognized author role')
        cursor=node['parent']
    messages.reverse()
    return tip,messages

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('conversation',type=Path)
    p.add_argument('--tip')
    p.add_argument('--format',choices=('json','text'),default='text')
    a=p.parse_args()
    try:
        with a.conversation.open('rb') as f:
            raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError('input exceeds 16 MiB')
        saved=json.loads(raw.decode('utf-8'),object_pairs_hook=unique)
        tip,rows=recover(saved,a.tip)
        if a.format=='json':
            output=json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),tip=tip,messages=rows),ensure_ascii=True,indent=2)+'\n'
        else:
            output=''.join(f"[{i}] {r['role']}\n{r['text']}\n\n" for i,r in enumerate(rows,1))
        sys.stdout.buffer.write(output.encode('utf-8'))
        return 0
    except (ValueError,OSError,RecursionError) as err:
        print(f'ThreadBranch: {err}',file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
