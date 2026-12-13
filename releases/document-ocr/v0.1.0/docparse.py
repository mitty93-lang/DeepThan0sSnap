"""DeepThan0sSnap File parsing and OCR (DS-CAP-05-03), MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import warnings
from zipfile import BadZipFile, ZipFile
from PIL import Image, ImageOps, UnidentifiedImageError
from office import office

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
CAPABILITY="DS-CAP-05-03"
SOURCE_CAP=64*1024*1024
TEXT_CAP=1024*1024
OUTPUT_CAP=16*1024*1024
PIXELS=32_000_000
KINDS={".pdf",".png",".jpg",".jpeg",".tif",".tiff",".docx",".xlsx",".pptx"}
LANG=re.compile(r"[a-zA-Z0-9_]{2,20}(?:\+[a-zA-Z0-9_]{2,20}){0,3}")


def copy_input(p,t):
    if not stat.S_ISREG(p.lstat().st_mode):raise ValueError("input must be a regular, non-symlink file")
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_BINARY",0))
    h=hashlib.sha256();size=0
    with os.fdopen(fd,"rb") as src,t.open("xb") as dst:
        before=os.fstat(src.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size>SOURCE_CAP:
            raise ValueError("input must be a regular file at most 64 MiB")
        while True:
            b=src.read(65536)
            if not b:break
            size+=len(b)
            if size>SOURCE_CAP:raise ValueError("input exceeds 64 MiB")
            h.update(b);dst.write(b)
        after=os.fstat(src.fileno())
    if (size,after.st_size,after.st_mtime_ns)!=(before.st_size,before.st_size,before.st_mtime_ns):
        raise ValueError("input changed during read")
    return h.hexdigest(),size


def command(name,args,base,deadline):
    binpath=shutil.which(name)
    if not binpath:raise ValueError(f"required local dependency not found: {name}")
    remaining=min(35,deadline-time.monotonic())
    if remaining<=0:raise ValueError("document processing budget exceeded")
    result=base/"process-output"
    env={**os.environ,"LC_ALL":"C","OMP_THREAD_LIMIT":"1"}
    try:
        with result.open("wb") as dst:
            proc=subprocess.run([binpath,*map(str,args)],stdin=subprocess.DEVNULL,stdout=dst,
                                stderr=subprocess.DEVNULL,timeout=remaining,check=False,env=env,cwd=base)
    except subprocess.TimeoutExpired as e:raise ValueError(f"{name} timed out") from e
    if proc.returncode:raise ValueError(f"{name} failed with exit code {proc.returncode}")
    with result.open("rb") as src:data=src.read(TEXT_CAP+1)
    if len(data)>TEXT_CAP:raise ValueError(f"{name} produced more than 1 MiB of text")
    return data.decode("utf-8","replace")


def unit(number,kind,method,text,**metadata):
    b=text.strip(" \r\n\t\f")
    if len(b.encode())>TEXT_CAP:raise ValueError("unit exceeds 1 MiB of text")
    return {"number":number,"unit_kind":kind,"method":method,
            "status":"text" if b else "no_text","text":b,**metadata}


def tesseract(p,lang,temp,deadline):
    return command("tesseract",[p,"stdout","-l",lang,"--psm","3"],temp,deadline)


def pages(p,temp,lang,mode,max_units,deadline):
    info=command("pdfinfo",[p],temp,deadline)
    m=re.search(r"^Pages:\s+(\d+)\s*$",info,re.M)
    if not m or not 1<=int(m[1])<=max_units:
        raise ValueError("PDF page count missing or above selected limit")
    for i in range(1,int(m[1])+1):
        if mode!="always":
            txt=command("pdftotext",["-f",i,"-l",i,"-layout","-enc","UTF-8",p,"-"],temp,deadline)
            if any(c.isalnum() for c in txt) or mode=="never":
                yield unit(i,"page","pdf_text_layer",txt)
                continue
        image=temp/"raster.png"
        command("pdftoppm",["-f",i,"-l",i,"-r","240","-scale-to","2600","-png","-singlefile",p,temp/"raster"],temp,deadline)
        try:yield unit(i,"page","tesseract",tesseract(image,lang,temp,deadline))
        finally:image.unlink(missing_ok=True)


def image_pages(p,temp,lang,mode,max_units,deadline):
    if mode=="never":raise ValueError("image inputs need OCR; remove --ocr never")
    with warnings.catch_warnings():
        warnings.simplefilter("error",Image.DecompressionBombWarning)
        with Image.open(p) as im:
            by_suffix={".png":"PNG",".jpg":"JPEG",".jpeg":"JPEG",".tif":"TIFF",".tiff":"TIFF"}
            if im.format!=by_suffix[p.suffix]:raise ValueError("image does not match its declared format")
            frames=getattr(im,"n_frames",1)
            if not 1<=frames<=max_units:raise ValueError("image frame count above selected limit")
            for i in range(frames):
                im.seek(i)
                if im.width*im.height>PIXELS:raise ValueError("image exceeds 32 megapixels")
                target=temp/"frame.png"
                ImageOps.exif_transpose(im).convert("RGB").save(target)
                try:yield unit(i+1,"page","tesseract",tesseract(target,lang,temp,deadline))
                finally:target.unlink(missing_ok=True)


def extract(p,lang,mode,max_units):
    suffix=p.suffix.lower()
    if suffix not in KINDS:raise ValueError("unsupported input format")
    with tempfile.TemporaryDirectory(prefix="deepthan0s-doc-") as root:
        tmp=Path(root);local=tmp/("document"+suffix)
        digest,size=copy_input(p,local)
        deadline=time.monotonic()+180
        if suffix==".pdf":
            stream=pages(local,tmp,lang,mode,max_units,deadline)
        elif suffix in {".docx",".pptx",".xlsx"}:
            stream=(unit(number,kind,"office_xml",text,**meta)
                    for number,kind,text,meta in office(local,suffix,max_units))
        else:stream=image_pages(local,tmp,lang,mode,max_units,deadline)
        total=0; data=[]
        for row in stream:
            total+=len(row["text"].encode())
            if total>OUTPUT_CAP:raise ValueError("document text exceeds 16 MiB")
            data.append(row)
        if not data:raise ValueError("document produced no units")
    return {"name":p.name,"format":suffix[1:],"sha256":digest,"bytes":size,"units":data}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("documents",type=Path,nargs="+")
    p.add_argument("--ocr",choices=("auto","always","never"),default="auto",help="controls PDF OCR; images always use OCR and Office files use plain XML")
    p.add_argument("--lang",default="eng")
    p.add_argument("--max-units",type=int,default=50)
    p.add_argument("--format",choices=("json","jsonl"),default="json")
    a=p.parse_args()
    try:
        if not LANG.fullmatch(a.lang) or not 1<=a.max_units<=100 or len(a.documents)>20:
            raise ValueError("expected a trained language list, 1–100 units and at most 20 documents")
        results=[];batch_bytes=0
        for n,d in enumerate(a.documents,1):
            try:row=extract(d,a.lang,a.ocr,a.max_units)
            except (OSError,ValueError,TypeError,RuntimeError,BadZipFile,UnidentifiedImageError,Image.DecompressionBombError,Image.DecompressionBombWarning) as e:
                raise ValueError(f"document {n}: {e.strerror if isinstance(e,OSError) and e.strerror else e}") from e
            results.append(row)
            batch_bytes+=sum(len(u["text"].encode()) for u in row["units"])
            if batch_bytes>OUTPUT_CAP:raise ValueError("batch text exceeds 16 MiB")
        if a.format=="json":
            print(json.dumps({"schema_version":1,"catalogue_id":CAPABILITY,"documents":results},ensure_ascii=False,indent=2))
        else:
            for r in results:
                info={k:v for k,v in r.items() if k!="units"}
                for u in r["units"]:
                    print(json.dumps({"schema_version":1,"catalogue_id":CAPABILITY,"document":info,**u},ensure_ascii=False))
    except (ValueError,RecursionError,UnicodeError) as e:
        p.exit(2,f"{e}\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
