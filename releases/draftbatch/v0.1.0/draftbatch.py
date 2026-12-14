"""Review a pinned set of three-way draft merges, then export approved bytes."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from draftmerge import merge,read
FILENAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,55}\.(?:md|txt)")
SIG=re.compile(r"[0-9a-f]{64}")

def digest(b): return hashlib.sha256(b).hexdigest()
def safe(name):
    if type(name) is not str or not FILENAME.fullmatch(name) or name.split(".")[0].upper() in (
        "CON","PRN","AUX","NUL",*[x+str(y) for x in ("COM","LPT") for y in range(1,10)]):
        raise ValueError("invalid plain-text filename")
    return name

def shape(d,fields):
    if type(d) is not dict or set(d)!=set(fields.split()): raise ValueError("expected fields: "+fields)

def pairs(xs):
    d={}
    for k,v in xs:
        if k in d: raise ValueError("duplicate JSON key")
        d[k]=v
    return d

def decode(data): return json.loads(data,object_pairs_hook=pairs)
def loaded(p,cap):
    with p.open("rb") as f: data=f.read(cap+1)
    if len(data)>cap: raise ValueError("file exceeds limit")
    return data

def review(plan,root):
    d=decode(plan);shape(d,"items")
    if type(d["items"]) is not list or not 1<=len(d["items"])<=24: raise ValueError("choose 1–24 reviewed documents")
    items={}; files={}
    for item in d["items"]:
        shape(item,"output base reviewed current")
        n=safe(item["output"])
        if n.casefold() in items: raise ValueError("duplicate case-insensitive output name")
        inputs=[]
        for field in ("base","reviewed","current"):
            s=item[field];shape(s,"file sha256")
            leaf=safe(s["file"]); pin=s["sha256"]
            if type(pin) is not str or not SIG.fullmatch(pin): raise ValueError("invalid SHA-256 pin")
            p=root/leaf
            if p.is_symlink() or not p.is_file(): raise ValueError("input must be a regular, non-symlink file")
            raw=read(p)
            if digest(raw)!=pin: raise ValueError("input digest mismatch: "+leaf)
            inputs.append(raw)
        report,merged=merge(*inputs);items[n.casefold()]={"output":n,**report}
        if merged is not None: files[n]=merged
    result={"schema":"deepthan0ssnap.draft-batch.v1","plan_sha256":digest(plan),
            "items":[items[n] for n in sorted(items)],"all_clean":len(files)==len(items)}
    return result,files

def approved_zip(approval,result,files):
    if not result["all_clean"]: raise ValueError("resolve all reported conflicts before export")
    shape(approval,"plan_sha256 outputs")
    if approval["plan_sha256"]!=result["plan_sha256"] or approval["outputs"]!={k:digest(v) for k,v in files.items()}:
        raise ValueError("approved plan and all output SHA-256 values must exactly match")
    payload=io.BytesIO()
    with ZipFile(payload,"w") as archive:
        for name,b in sorted(files.items()):
            info=ZipInfo(name,(2026,12,14,0,0,0)); info.create_system=3; info.external_attr=0o100644<<16
            archive.writestr(info,b,compress_type=ZIP_DEFLATED,compresslevel=9)
    return payload.getvalue()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan",type=Path); ap.add_argument("inputs",type=Path)
    ap.add_argument("--approval",type=Path); ap.add_argument("--output-zip",type=Path)
    a=ap.parse_args()
    try:
        if (a.approval is None)!=(a.output_zip is None): raise ValueError("supply approval and output together")
        result,files=review(loaded(a.plan,65536),a.inputs)
        if a.approval is not None and result["all_clean"]:
            bundle=approved_zip(decode(loaded(a.approval,65536)),result,files)
            with a.output_zip.open("xb") as out: out.write(bundle)
            result["zip_sha256"]=digest(bundle)
    except (OSError,ValueError,TypeError,RecursionError) as e: ap.exit(2,"DraftBatch: "+str(e)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(not result["all_clean"])

if __name__=="__main__": raise SystemExit(main())
