"""Compile reviewed, saved Markdown model cards into pinned registry metadata."""
import argparse,hashlib,json,re,sys
from pathlib import Path
import yaml

NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.md\Z',re.I)
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,150}\Z')
FIELDS=['license','pipeline_tag','library_name','language','tags','datasets','base_model']
class Strict(yaml.BaseLoader):
    def construct_mapping(self,node,deep=False):
        m={}
        for k,v in node.value:
            key=self.construct_object(k,deep=deep)
            if not isinstance(key,str) or key in m:
                raise ValueError('duplicate or nonscalar YAML field')
            m[key]=self.construct_object(v,deep=deep)
        return m
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,cap):
    with p.open('rb') as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError('input exceeds limit')
    return b
def front(text):
    lines=text.splitlines()
    if not lines or lines[0]!='---':return {}
    try:end=lines.index('---',1)
    except ValueError as e:raise ValueError('unclosed front matter') from e
    header='\n'.join(lines[1:end])
    if len(header)>65536:raise ValueError('front matter exceeds limit')
    depth=0
    for i,event in enumerate(yaml.parse(header,Loader=yaml.BaseLoader)):
        if i>4096 or isinstance(event,yaml.events.AliasEvent) or getattr(event,'anchor',None) or getattr(event,'tag',None):
            raise ValueError('YAML event limit or explicit tag/anchor/alias refused')
        if isinstance(event,(yaml.events.MappingStartEvent,yaml.events.SequenceStartEvent)):depth+=1
        if depth>12:raise ValueError('YAML nesting too deep')
        if isinstance(event,(yaml.events.MappingEndEvent,yaml.events.SequenceEndEvent)):depth-=1
    d=yaml.load(header,Loader=Strict)
    if d is None:return {}
    if not isinstance(d,dict):raise ValueError('front matter must be a mapping')
    return d
def select(d):
    result={}
    for k in FIELDS:
        if k not in d:continue
        v=d[k]
        if k in ('license','pipeline_tag','library_name'):
            if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError(f'invalid {k}')
        else:
            if isinstance(v,str):v=[v]
            if not isinstance(v,list) or not 1<=len(v)<=128 or any(not isinstance(item,str) or not ID.fullmatch(item) for item in v) or len(set(v))!=len(v):
                raise ValueError(f'invalid or duplicate {k}')
        result[k]=v
    return result
def compile_cards(root,roster):
    root=root.resolve(strict=True)
    rows=json.loads(read(roster,1<<20),object_pairs_hook=unique)
    if not root.is_dir() or not isinstance(rows,list) or not 1<=len(rows)<=100:raise ValueError('invalid root or roster')
    cards=[];identities=set();files=set()
    for v in rows:
        if not isinstance(v,dict) or set(v)!={'id','file','sha256'}:raise ValueError('invalid card declaration')
        i,n,h=(v[k] for k in ('id','file','sha256'))
        if not isinstance(i,str) or not ID.fullmatch(i) or i.casefold() in identities or not isinstance(n,str) or not NAME.fullmatch(n) or n.casefold() in files:
            raise ValueError('invalid or repeated id/file')
        identities.add(i.casefold());files.add(n.casefold())
        p=root/n
        if p.resolve(strict=True)!=p or not p.is_file():raise ValueError('source alias or nonfile refused')
        b=read(p,512<<10)
        if sha(b)!=h:raise ValueError('card source checksum mismatch')
        d=front(b.decode('utf-8-sig'));meta=select(d)
        cards.append(dict(id=i,file=n,sha256=h,declared=meta,
            missing_discovery_fields=[k for k in ('license','pipeline_tag') if k not in meta],ignored_field_count=len(set(d)-set(FIELDS))))
    return dict(schema='cardbridge.v1',records=sorted(cards,key=lambda c:c['id']))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('roster',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(compile_cards(a.root,a.roster),indent=2));return 0
    except (OSError,ValueError,yaml.YAMLError,RecursionError) as e:
        print(f'CardBridge: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
