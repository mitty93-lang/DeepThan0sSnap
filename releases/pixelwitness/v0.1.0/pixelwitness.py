"""Verify exact color counts inside declared rectangles in a local PNG."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import warnings
from PIL import Image,ImageOps

MAX=16<<20
MAX_PIXELS=10_000_000
PAT=re.compile(r'#[0-9a-fA-F]{8}\Z')
KEY=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z')
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def read(p,limit):
    with p.open('rb') as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError('input exceeds byte limit')
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(img,spec):
    raw=read(img,MAX);dig=sha(raw)
    req=json.loads(read(spec,1<<20),object_pairs_hook=unique)
    if not isinstance(req,dict) or set(req)!={'source_sha256','regions'} or req['source_sha256']!=dig:
        raise ValueError('source SHA-256 mismatch or invalid manifest')
    regions=req['regions']
    if not isinstance(regions,list) or not 1<=len(regions)<=100:raise ValueError('expected 1 to 100 regions')
    with warnings.catch_warnings():
        warnings.simplefilter('error',Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw),formats=['PNG']) as source:
            if source.width*source.height>MAX_PIXELS or getattr(source,'n_frames',1)!=1:
                raise ValueError('oversize or animated PNG not supported')
            upright=ImageOps.exif_transpose(source).convert('RGBA')
    w,h=upright.size
    pixels=upright.load()
    seen=set();findings=[];total=0
    for item in regions:
        if not isinstance(item,dict) or set(item)!={'id','box','expected'}:raise ValueError('region requires id, box and expected')
        name,box,expected=(item[k] for k in ('id','box','expected'))
        if not isinstance(name,str) or not KEY.fullmatch(name) or name in seen:raise ValueError('invalid or repeated region ID')
        seen.add(name)
        if not isinstance(box,list) or len(box)!=4 or any(type(v) is not int for v in box):raise ValueError('invalid pixel box')
        a,b,c,d=box
        if not 0<=a<c<=w or not 0<=b<d<=h:raise ValueError('region outside image')
        area=(c-a)*(d-b);total+=area
        if total>MAX_PIXELS:raise ValueError('region workload limit')
        if not isinstance(expected,dict) or not 1<=len(expected)<=32:raise ValueError('expected 1 to 32 colors')
        exp={}
        for s,count in expected.items():
            if not PAT.fullmatch(s) or type(count) is not int or not 0<=count<=area or s.upper() in exp:
                raise ValueError('invalid expected RGBA count')
            exp[s.upper()]=count
        if sum(exp.values())>area:raise ValueError('expected counts exceed region area')
        resolved={tuple(bytes.fromhex(s[1:])):s for s in exp}
        counts=Counter();first={};transparent=0
        for y in range(b,d):
            for x in range(a,c):
                color=pixels[x,y]
                transparent+=color[3]==0
                s=resolved.get(color)
                if s is not None:
                    counts[s]+=1
                    first.setdefault(s,[x,y])
        metrics=[dict(rgba=s,expected=exp[s],actual=counts[s],first=first.get(s)) for s in sorted(exp)]
        findings.append(dict(id=name,box=box,pixels=area,fully_transparent=transparent,unlisted=area-sum(counts.values()),
            colors=metrics,passed=all(m['actual']==m['expected'] for m in metrics)))
    return dict(source_sha256=dig,upright_dimensions=[w,h],regions=findings,passed=all(x['passed'] for x in findings))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('png',type=Path);p.add_argument('expectations',type=Path)
    a=p.parse_args()
    try:
        report=verify(a.png,a.expectations)
        print(json.dumps(report,indent=2));return 0 if report['passed'] else 1
    except (OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning,RecursionError) as e:
        print(f'PixelWitness: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
