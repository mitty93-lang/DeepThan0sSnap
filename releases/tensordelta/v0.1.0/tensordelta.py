"""Compare numerical tensor values in two local F32/F64 SafeTensors files."""
import argparse
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

LIMIT = 64 << 20
WIDTH = {'F32': ('f', 4), 'F64': ('d', 8)}
def unique(items):
    obj = {}
    for k,v in items:
        if k in obj:
            raise ValueError('duplicate JSON field')
        obj[k] = v
    return obj

def open_tensor(stack, path):
    f = stack.enter_context(path.open('rb'))
    size = f.seek(0, 2)
    if not 10 <= size <= LIMIT:
        raise ValueError('file must be between 10 bytes and 64 MiB')
    f.seek(0)
    header_len = int.from_bytes(f.read(8), 'little')
    if not 2 <= header_len <= min(size-8, 1024*1024):
        raise ValueError('header length out of bounds')
    hdr = json.loads(f.read(header_len).decode('utf-8'), object_pairs_hook=unique)
    if not isinstance(hdr, dict):
        raise ValueError('expected header object')
    md = hdr.pop('__metadata__', {})
    if not isinstance(md,dict) or any(not isinstance(v,str) for v in md.values()):
        raise ValueError('invalid SafeTensors metadata')
    items = []
    for name,spec in hdr.items():
        if not name or not isinstance(spec,dict) or set(spec) != {'dtype','shape','data_offsets'}:
            raise ValueError('invalid tensor declaration')
        dt,s,offsets = (spec[k] for k in ('dtype','shape','data_offsets'))
        if not isinstance(dt,str) or dt not in WIDTH or not isinstance(s,list) or len(s)>16 or any(type(v) is not int or not 0<=v<=LIMIT for v in s):
            raise ValueError('unsupported dtype or shape')
        if not isinstance(offsets,list) or len(offsets)!=2 or any(type(v) is not int for v in offsets):
            raise ValueError('invalid offsets')
        a,b=offsets
        if not 0<=a<=b<=size-8-header_len or math.prod(s)*WIDTH[dt][1]!=b-a:
            raise ValueError('invalid byte range')
        items.append((a,b,name))
    cursor = 0
    for a,b,_ in sorted(items):
        if a!=cursor:
            raise ValueError('overlapping or uncovered payload')
        cursor=b
    if cursor != size-8-header_len:
        raise ValueError('uncovered payload')
    f.seek(0)
    sha=hashlib.file_digest(f,'sha256').hexdigest()
    return f, hdr, 8+header_len, sha

def comparison(left,right,absolute,relative):
    with ExitStack() as stack:
        fa,ha,basea,shaa=open_tensor(stack,left)
        fb,hb,baseb,shab=open_tensor(stack,right)
        rows=[]
        for name in sorted(ha.keys() | hb.keys()):
            if name not in ha or name not in hb:
                rows.append(dict(name=name,status='added' if name in hb else 'removed'))
                continue
            a,b=ha[name],hb[name]
            if a['shape']!=b['shape']:
                rows.append(dict(name=name,status='shape_changed',old=a['shape'],new=b['shape']))
                continue
            for f,base,s in ((fa,basea,a),(fb,baseb,b)):
                f.seek(base+s['data_offsets'][0])
            fmta,wa=WIDTH[a['dtype']]
            fmtb,wb=WIDTH[b['dtype']]
            count=math.prod(a['shape'])
            changed=outside=0
            maximum=0.0
            first=None
            for i in range(0,count,4096):
                n=min(count-i,4096)
                av=struct.iter_unpack('<'+fmta,fa.read(wa*n))
                bv=struct.iter_unpack('<'+fmtb,fb.read(wb*n))
                for j,((x,),(y,)) in enumerate(zip(av,bv,strict=True)):
                    gap=abs(x-y)
                    if not math.isfinite(gap):
                        raise ValueError(f'nonfinite or unrepresentable delta: {name}')
                    changed+=x!=y
                    maximum=max(maximum,gap)
                    if not math.isclose(x,y,abs_tol=absolute,rel_tol=relative):
                        outside+=1
                        if first is None:
                            first=i+j
            rows.append(dict(name=name,status='outside_tolerance' if outside else ('within_tolerance' if changed else 'exact'),
                shape=a['shape'],before_dtype=a['dtype'],after_dtype=b['dtype'],values=count,changed=changed,
                outside=outside,max_absolute=maximum,first_outside_flat_index=first))
        return dict(input_sha256={'before':shaa,'after':shab},absolute_tolerance=absolute,relative_tolerance=relative,tensors=rows,
                    passed=all(r['status'] in ('exact','within_tolerance') for r in rows))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('before',type=Path)
    p.add_argument('after',type=Path)
    p.add_argument('--atol',type=float,default=0)
    p.add_argument('--rtol',type=float,default=0)
    a=p.parse_args()
    try:
        if not math.isfinite(a.atol) or a.atol<0 or not 0<=a.rtol<1:
            raise ValueError('need finite atol >= 0 and 0 <= rtol < 1')
        result=comparison(a.before,a.after,a.atol,a.rtol)
        print(json.dumps(result,indent=2,allow_nan=False))
        return 0 if result['passed'] else 1
    except (ValueError,OSError,RecursionError,struct.error) as exc:
        print(f'TensorDelta: {exc}',file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
