"""Arrange supplied local images into a labeled comparison sheet."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps,UnidentifiedImageError

LIMIT=8*1024**2
BACKGROUND=(245,247,250)
PANEL=(255,255,255)
LETTER={"A":["01110","10001","10001","11111","10001","10001","10001"],
        "B":["11110","10001","10001","11110","10001","10001","11110"],
        "C":["01111","10000","10000","10000","10000","10000","01111"],
        "D":["11110","10001","10001","10001","10001","10001","11110"]}


def load(path):
    with path.open("rb") as f:
        raw=f.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("image exceeds 8 MiB")
    with Image.open(BytesIO(raw),formats=["PNG","JPEG"]) as im:
        if im.width>4096 or im.height>4096 or im.width*im.height>8_000_000 or getattr(im,"n_frames",1)!=1:
            raise ValueError("use one still PNG/JPEG within dimension limits")
        size=im.size
        orient=im.getexif().get(274,1)
        normalized=ImageOps.exif_transpose(im).convert("RGBA")
        normalized.info.clear()
    return normalized,{"source_sha256":hashlib.sha256(raw).hexdigest(),"source_bytes":len(raw),
                       "encoded_size":list(size),"oriented_size":list(normalized.size),
                       "orientation_applied":orient if isinstance(orient,int) and 1<=orient<=8 else 1}


def label(draw,c,x,y):
    for j,row in enumerate(LETTER[c]):
        for i,mode in enumerate(row):
            if mode=="1":
                draw.rectangle((x+3*i,y+3*j,x+3*i+2,y+3*j+2),fill=(15,39,65))


def sheet(paths,cell):
    if type(cell)!=int or not 128<=cell<=768 or not 1<=len(paths)<=4:
        raise ValueError("use 1–4 images and a cell size 128–768")
    border,title=12,32
    cols=min(len(paths),2)
    rows=(len(paths)+1)//2
    width=cols*cell+(cols+1)*border
    height=rows*(cell+title)+(rows+1)*border
    out=Image.new("RGB",(width,height),BACKGROUND)
    paint=ImageDraw.Draw(out)
    panels=[]
    for i,p in enumerate(paths):
        im,details=load(p)
        x=border+(i%cols)*(cell+border)
        y=border+(i//cols)*(cell+title+border)
        paint.rectangle((x,y,x+cell-1,y+cell+title-1),fill=PANEL)
        mark="ABCD"[i]
        label(paint,mark,x+8,y+5)
        im.thumbnail((cell,cell),Image.Resampling.LANCZOS)
        left=x+(cell-im.width)//2
        top=y+title+(cell-im.height)//2
        out.paste(im,(left,top),im.getchannel("A"))
        panels.append({"panel":mark,"panel_rect":[x,y,x+cell,y+cell+title],
                       "content_rect":[left,top,left+im.width,top+im.height],**details})
    stream=BytesIO()
    out.save(stream,"PNG",compress_level=9,optimize=False)
    png=stream.getvalue()
    return png,{"output_sha256":hashlib.sha256(png).hexdigest(),"size":[width,height],
                "panels":panels,"coordinate_format":"left, top, right-exclusive, bottom-exclusive"}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("images",nargs="+",type=Path)
    p.add_argument("--cell",type=int,default=512)
    a=p.parse_args()
    try:
        png,report=sheet(a.images,a.cell)
        with a.output.open("xb") as f:
            f.write(png)
        print(json.dumps(report,indent=2,sort_keys=True))
    except (OSError,ValueError,UnidentifiedImageError,Image.DecompressionBombError) as e:
        p.exit(2,"image error: unsupported input, size limit, or output already exists\n")


if __name__=="__main__":
    main()
