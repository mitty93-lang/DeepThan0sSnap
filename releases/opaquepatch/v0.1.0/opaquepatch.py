"""Replace selected PNG regions on a verified non-overwriting local copy."""
import argparse,hashlib,io,json,os,re,sys,tempfile,warnings
from pathlib import Path
from PIL import Image,ImageOps
BYTES=16<<20
PIXELS=10_000_000
COLOR=re.compile(r'#[0-9a-fA-F]{6}\Z')
def get(p,maxbytes):
    with p.open('rb') as f:data=f.read(maxbytes+1)
    if len(data)>maxbytes:raise ValueError('input exceeds size limit')
    return data
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def decode(raw):
    with warnings.catch_warnings():
        warnings.simplefilter('error',Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw),formats=['PNG']) as src:
            if src.width*src.height>PIXELS or getattr(src,'n_frames',1)!=1:
                raise ValueError('oversize or animated PNG')
            return ImageOps.exif_transpose(src).convert('RGBA')
def intervals(ranges):
    result=[]
    for a,b in sorted(ranges):
        if not result or a>result[-1][1]:result.append([a,b])
        else:result[-1][1]=max(result[-1][1],b)
    return result
def apply(src,plan,out):
    raw=get(src,BYTES)
    spec=json.loads(get(plan,1<<18),object_pairs_hook=unique)
    if not isinstance(spec,dict) or set(spec)!={'source_sha256','color','boxes'} or sha(raw)!=spec['source_sha256']:
        raise ValueError('invalid plan or source SHA-256 mismatch')
    c=spec['color'];boxes=spec['boxes']
    if not isinstance(c,str) or not COLOR.fullmatch(c) or not isinstance(boxes,list) or not 1<=len(boxes)<=200:
        raise ValueError('expected opaque RGB and 1 to 200 boxes')
    fill=bytes.fromhex(c[1:])+b'\xff'
    image=decode(raw);w,h=image.size
    rows={}
    total_rows=0
    for box in boxes:
        if not isinstance(box,list) or len(box)!=4 or any(type(v)is not int for v in box):
            raise ValueError('invalid box')
        l,t,r,b=box
        if not 0<=l<r<=w or not 0<=t<b<=h:raise ValueError('box outside upright image')
        total_rows+=b-t
        if total_rows>200000:raise ValueError('region workload exceeds bound')
        for y in range(t,b):rows.setdefault(y,[]).append((l,r))
    before=image.tobytes()
    expected=bytearray(before);changed=covered=0
    for y,ranges in rows.items():
        for a,b in intervals(ranges):
            start=(y*w+a)*4;end=(y*w+b)*4
            changed+=sum(before[i:i+4]!=fill for i in range(start,end,4))
            covered+=b-a
            expected[start:end]=fill*(b-a)
    rendered=Image.frombytes('RGBA',(w,h),bytes(expected))
    with tempfile.TemporaryDirectory(prefix='opaque-',dir=out.parent) as d:
        temporary=Path(d)/'render.png';rendered.save(temporary,format='PNG',compress_level=9)
        payload=temporary.read_bytes()
        with Image.open(io.BytesIO(payload)) as check:
            if check.format!='PNG' or check.size!=(w,h) or check.mode!='RGBA' or check.info or check.tobytes()!=expected:
                raise ValueError('written image did not pass pixel/no-metadata verification')
        os.link(temporary,out)
    return dict(input_sha256=sha(raw),output_sha256=sha(payload),upright_dimensions=[w,h],covered_pixels=covered,
                RGBA_values_changed=changed,outside_pixels_preserved=w*h-covered,rectangles=boxes)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('plan',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(apply(a.source,a.plan,a.output),indent=2));return 0
    except (OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning,RecursionError) as e:
        print(f'OpaquePatch: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
