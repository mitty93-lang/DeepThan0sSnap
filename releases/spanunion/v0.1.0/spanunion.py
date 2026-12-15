"""Pack overlapping UTF-8 excerpt ranges and recover their exact original bytes."""
import argparse,hashlib,json,re,sys
from pathlib import Path,PurePosixPath

CAP=8<<20
KEY=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def load(path,limit):
    with path.open('rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('input too large')
    return b
def document(root,name):
    if not isinstance(name,str) or not name or name.startswith('/') or '\\' in name or any(p in ('','.','..') or ':' in p for p in name.split('/')):
        raise ValueError('expected a relative source path')
    p=root.joinpath(*PurePosixPath(name).parts)
    if p.resolve(strict=True)!=p or not p.is_file():
        raise ValueError('source alias or nonfile refused')
    return p
def integer(x):return type(x) is int
def pack(root,spec):
    root=root.resolve(strict=True)
    rs=json.loads(load(spec,1<<20),object_pairs_hook=unique)
    if not isinstance(rs,list) or not 1<=len(rs)<=400:raise ValueError('expected 1 to 400 explicit ranges')
    seen=set();files={};groups={};requested=0;total=0
    for r in rs:
        if not isinstance(r,dict) or set(r)!={'id','source','sha256','start','end'}:raise ValueError('invalid descriptor')
        key,name,d,a,b=(r[x] for x in ('id','source','sha256','start','end'))
        if not isinstance(key,str) or not KEY.fullmatch(key) or key in seen:raise ValueError('invalid or duplicate excerpt ID')
        seen.add(key)
        if not isinstance(name,str):raise ValueError('invalid source name')
        if name not in files:
            data=load(document(root,name),CAP-total)
            total+=len(data);data.decode('utf-8');files[name]=(data,sha(data))
        data,digest=files[name]
        if d!=digest:raise ValueError('source digest mismatch')
        if not integer(a) or not integer(b) or not 0<=a<b<=len(data):raise ValueError('invalid byte range')
        excerpt=data[a:b];excerpt.decode('utf-8')
        requested+=len(excerpt)
        if requested>4*CAP:raise ValueError('total requested bytes too large')
        groups.setdefault(name,[]).append((a,b,key,sha(excerpt)))
    blocks=[];index={}
    for name,items in sorted(groups.items()):
        data,d=files[name]
        ranges=[]
        for a,b,key,dig in sorted(items):
            if not ranges or a>ranges[-1][1]:
                ranges.append([a,b,[]])
            block=ranges[-1]
            block[1]=max(block[1],b)
            block[2].append((a,b,key,dig))
        for a,b,records in ranges:
            k=len(blocks);packed=data[a:b]
            blocks.append(dict(source=name,source_sha256=d,source_start=a,source_end=b,text=packed.decode('utf-8'),sha256=sha(packed)))
            for x,y,key,dig in records:index[key]=dict(block=k,start=x-a,end=y-a,sha256=dig)
    stored=sum(b['source_end']-b['source_start'] for b in blocks)
    return dict(format='spanunion.v1',requested_bytes=requested,stored_context_bytes=stored,saved_context_bytes=requested-stored,blocks=blocks,excerpts=index)
def recover(path,key):
    obj=json.loads(load(path,8*CAP),object_pairs_hook=unique)
    if not isinstance(obj,dict) or obj.get('format')!='spanunion.v1' or not isinstance(obj.get('excerpts'),dict) or not isinstance(obj.get('blocks'),list):raise ValueError('invalid bundle')
    r=obj['excerpts'][key]
    if not isinstance(r,dict):raise ValueError('invalid excerpt map')
    idx,a,b=(r[k] for k in ('block','start','end'))
    if not all(integer(v) for v in (idx,a,b)) or not 0<=idx<len(obj['blocks']):raise ValueError('invalid excerpt map bounds')
    block=obj['blocks'][idx]
    if not isinstance(block,dict) or not isinstance(block.get('text'),str):raise ValueError('invalid block')
    data=block['text'].encode('utf-8')
    if sha(data)!=block['sha256'] or not 0<=a<b<=len(data):raise ValueError('block digest or range mismatch')
    out=data[a:b]
    if sha(out)!=r['sha256']:raise ValueError('excerpt digest mismatch')
    out.decode('utf-8')
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__)
    cmds=p.add_subparsers(dest='cmd',required=True)
    x=cmds.add_parser('pack');x.add_argument('root',type=Path);x.add_argument('request',type=Path)
    x=cmds.add_parser('recover');x.add_argument('bundle',type=Path);x.add_argument('id')
    a=p.parse_args()
    try:
        if a.cmd=='pack':
            data=(json.dumps(pack(a.root,a.request),indent=2,ensure_ascii=False)+'\n').encode('utf-8');sys.stdout.buffer.write(data)
        else:
            sys.stdout.buffer.write(recover(a.bundle,a.id))
        return 0
    except (OSError,ValueError,KeyError,RecursionError) as e:
        print(f'SpanUnion: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
