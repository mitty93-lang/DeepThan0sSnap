"""Search local approved PNGs with a deterministic grayscale layout hash."""
from argparse import ArgumentParser
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys

from PIL import Image, ImageOps


def regular(root,name):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}\.png",name):
        raise ValueError("require simple PNG basenames")
    p=root/name
    if p.is_symlink() or not p.is_file(): raise ValueError("expected regular local PNG")
    with p.open("rb") as f: raw=f.read(3_000_001)
    if len(raw)>3_000_000: raise ValueError("PNG exceeds 3 MB")
    return raw


def measure(raw):
    with Image.open(io.BytesIO(raw),formats=["PNG"]) as im:
        w,h=im.size
        if not 1<=w<=4096 or not 1<=h<=4096 or getattr(im,"n_frames",1)!=1:
            raise ValueError("unsupported size or multiframe PNG")
        rgb=im.convert("RGBA")
        pale=Image.new("RGBA",rgb.size,"white")
        gray=ImageOps.grayscale(Image.alpha_composite(pale,rgb))
        a=gray.resize((8,8),resample=Image.Resampling.BOX).tobytes()
    bits=0
    total=sum(a)
    for v in a:
        bits=(bits<<1)|int(v*len(a)>total)
    return w,h,bits,sha256(raw).hexdigest()


def search(root,manifest):
    names=manifest["archive"]
    limit=manifest["max_distance"]
    if not isinstance(names,list) or not 1<=len(names)<=100 or type(limit) is not int or not 0<=limit<=64:
        raise ValueError("bounded archive and distance required")
    q=measure(regular(root,manifest["query"]))
    seen=set()
    matches=[]
    for name in names:
        raw=regular(root,name)
        if name in seen: raise ValueError("duplicate archive entry")
        seen.add(name)
        r=measure(raw)
        if r[3]==q[3]:
            category="byte_exact"
            distance=0
        else:
            # Reject large aspect ratio changes without floating-point rounding.
            a,b=q[0]*r[1],r[0]*q[1]
            if 20*abs(a-b)>max(a,b): continue
            distance=(r[2]^q[2]).bit_count()
            if distance>limit: continue
            category="visual_candidate"
        matches.append(dict(file=name,status=category,distance=distance))
    matches.sort(key=lambda r:(r["status"]!="byte_exact",r["distance"],r["file"]))
    return dict(status="matches" if matches else "no_match",examined=len(names),matches=matches)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    a=p.parse_args()
    try:
        with a.manifest.open("rb") as f: raw=f.read(100001)
        if len(raw)>100000: raise ValueError("manifest exceeds 100 kB")
        result=search(a.manifest.resolve().parent,json.loads(raw))
    except (OSError,ValueError,TypeError,KeyError,RecursionError,Image.DecompressionBombError):
        print("Input error: invalid or unreadable local PNG or manifest.",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="no_match")


if __name__=="__main__":
    sys.exit(main())
