"""Project explicitly declared scalar fields into a minimized local JSONL copy."""
import argparse,hashlib,json,math,re,sys
from pathlib import Path
LIM=16<<20
LABEL=re.compile(r'[a-z][a-z0-9_]{0,63}\Z')
INT=re.compile(r'(?:0|[1-9][0-9]*)\Z')
def unique(pairs):
    a={}
    for k,v in pairs:
        if k in a:raise ValueError('duplicate JSON key')
        a[k]=v
    return a
def unsupported(k):raise ValueError('non-finite JSON token')
def parse(b):return json.loads(b,object_pairs_hook=unique,parse_constant=unsupported)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,n):
    with p.open('rb') as f:b=f.read(n+1)
    if len(b)>n:raise ValueError('input exceeds bound')
    return b
def pointer(s):
    if not isinstance(s,str) or not s.startswith('/') or len(s)>400 or re.search(r'~(?![01])',s):
        raise ValueError('invalid nonempty JSON Pointer')
    parts=s[1:].split('/')
    if not 1<=len(parts)<=16:raise ValueError('pointer depth outside bound')
    return [p.replace('~1','/').replace('~0','~') for p in parts]
MISSING=object()
def locate(value,parts):
    for key in parts:
        if isinstance(value,dict):
            value=value.get(key,MISSING)
        elif isinstance(value,list) and len(key)<=8 and INT.fullmatch(key):
            index=int(key)
            value=value[index] if index<len(value) else MISSING
        else:
            return MISSING
        if value is MISSING:return MISSING
    return value
def valid(v,kind):
    return (kind=='string' and isinstance(v,str) and len(v)<=4096
            or kind=='integer' and type(v)is int and abs(v)<=2**53-1
            or kind=='boolean' and type(v)is bool
            or kind=='number' and type(v) in (int,float) and abs(v)<=2**53-1 and math.isfinite(v)
            or kind=='null' and v is None)
def project(data,plan):
    d=parse(plan)
    if not isinstance(d,dict) or set(d)!={'source_sha256','fields'} or d['source_sha256']!=sha(data):
        raise ValueError('plan shape or source SHA-256 mismatch')
    fields=d['fields']
    if not isinstance(fields,list) or not 1<=len(fields)<=32:raise ValueError('expected 1 to 32 fields')
    compiled=[];names=set()
    for f in fields:
        if not isinstance(f,dict) or set(f)!={'name','pointer','type','required'}:raise ValueError('invalid field')
        name,p,kind,r=(f[k] for k in ('name','pointer','type','required'))
        if not isinstance(name,str) or not LABEL.fullmatch(name) or name in names or kind not in ('string','integer','boolean','number','null') or type(r)is not bool:
            raise ValueError('invalid or repeated output field')
        names.add(name);compiled.append((name,pointer(p),kind,r))
    rows=[];holds=[];physical=0;seen=0
    for line in data.split(b'\n'):
        physical+=1
        if not line.strip():continue
        seen+=1
        if seen>50000 or len(line)>512<<10:raise ValueError('record bound exceeded')
        entry=parse(line)
        if not isinstance(entry,dict):raise ValueError(f'line {physical} must be an object')
        out={};issues=[]
        for field,p,kind,required in compiled:
            v=locate(entry,p)
            if v is MISSING:
                if required:issues.append(dict(field=field,reason='missing'))
            elif valid(v,kind):
                if isinstance(v,str):v.encode('utf-8')
                out[field]=v
            else:
                issues.append(dict(field=field,reason='wrong_type_or_bound'))
        if issues:holds.append(dict(line=physical,issues=issues))
        else:rows.append(out)
    if not seen:raise ValueError('no data records')
    b=''.join(json.dumps(row,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n' for row in rows).encode('utf-8')
    return b,dict(source_sha256=sha(data),plan_sha256=sha(plan),projected_sha256=sha(b),accepted=len(rows),withheld=len(holds),issues=holds)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('jsonl',type=Path);p.add_argument('plan',type=Path)
    p.add_argument('--receipt',action='store_true');p.add_argument('--require-all',action='store_true')
    a=p.parse_args()
    try:
        b,r=project(get(a.jsonl,LIM),get(a.plan,1<<20))
        if a.require_all and r['withheld']:
            if a.receipt:print(json.dumps(r,indent=2))
            return 1
        if a.receipt:print(json.dumps(r,indent=2))
        else:sys.stdout.buffer.write(b)
        return 0
    except (OSError,ValueError,OverflowError,RecursionError) as e:
        print(f'ExportProjection: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
