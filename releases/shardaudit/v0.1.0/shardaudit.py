"""Reverify a local data-only checkpoint handoff against a pinned ShardLoom receipt."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
HEX=re.compile("[0-9a-f]{64}")
NAME=re.compile("[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
RES={"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(10)),*(f"LPT{i}" for i in range(10))}
RECEIPT=".shardloom-receipt.json"
INDEX="model.safetensors.index.json"
def valid(s,pat):return type(s) is str and pat.fullmatch(s) is not None
def goodname(s):
    return valid(s,NAME) and s.split(".")[0].upper() not in RES and not s.endswith(".")
def shape(d,k):
    if type(d) is not dict or set(d)!=set(k.split()):raise ValueError("expected keys: "+k)
def h(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def decode(b):return json.loads(b,object_pairs_hook=pairs)
def review(receipt,pin,root,max_bytes=1<<40):
    if not valid(pin,HEX) or h(receipt)!=pin:raise ValueError("receipt digest does not match")
    if type(max_bytes) is not int or not 1<=max_bytes<=1<<42:raise ValueError("invalid scan byte limit")
    r=decode(receipt);shape(r,"repository revision bytes files mode verified")
    if r["verified"] is not True or r["mode"] not in ("metadata","checkpoint"):raise ValueError("expected verified ShardLoom transfer receipt")
    fs=r["files"]
    if type(fs) is not dict or not 2<=len(fs)<=10000 or not {"config.json","LICENSE"}<=set(fs):
        raise ValueError("receipt must cover config, license and a bounded inventory")
    seen=set(); total=0; weights=set()
    for n,d in sorted(fs.items()):
        shape(d,"size sha256")
        if not goodname(n) or n.casefold() in seen or type(d["size"]) is not int or d["size"]<0 or not valid(d["sha256"],HEX):
            raise ValueError("unsafe or ambiguous receipt filename, size or digest")
        seen.add(n.casefold());total+=d["size"]
        if n.endswith(".safetensors"):weights.add(n)
    if total>max_bytes or type(r["bytes"]) is not int or total!=r["bytes"]:raise ValueError("receipt size mismatch or exceeds scan limit")
    if (r["mode"]=="checkpoint")!=bool(weights):raise ValueError("receipt mode and declared shards disagree")
    if root.is_symlink() or not root.is_dir():raise ValueError("use a trusted non-symlink checkpoint folder")
    issues=[]; actual={}
    for idx,p in enumerate(root.iterdir(),1):
        if idx>10001:raise ValueError("folder exceeds 10001 entries")
        actual[p.name]=p
    for n in sorted(set(actual)-set(fs)-{RECEIPT}):
        if goodname(n):issues.append(dict(file=n,reason="unlisted_entry"))
        else:issues.append(dict(file=None,reason="unlisted_unsafe_name"))
    if RECEIPT in actual:
        q=actual[RECEIPT]
        if q.is_symlink() or not q.is_file():issues.append(dict(file=RECEIPT,reason="nonregular_receipt_file"))
        else:
            with q.open("rb") as f: b=f.read(len(receipt)+1)
            if b!=receipt:issues.append(dict(file=RECEIPT,reason="embedded_receipt_differs"))
    valid_files=set(); index_data=None
    for n,d in sorted(fs.items()):
        p=actual.get(n)
        if p is None:issues.append(dict(file=n,reason="missing"));continue
        st=p.stat(follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode):issues.append(dict(file=n,reason="nonregular"));continue
        if st.st_size!=d["size"]:issues.append(dict(file=n,reason="size_changed"));continue
        if n==INDEX and d["size"]>8*2**20:
            issues.append(dict(file=n,reason="index_exceeds_review_limit"));continue
        remaining=d["size"]; sha=hashlib.sha256(); indexbuf=[]
        with p.open("rb") as f:
            while remaining:
                data=f.read(min(remaining,1<<20))
                if not data:break
                remaining-=len(data);sha.update(data)
                if n==INDEX:indexbuf.append(data)
            extra=f.read(1)
        if remaining or extra or sha.hexdigest()!=d["sha256"]:
            issues.append(dict(file=n,reason="hash_or_size_changed"));continue
        valid_files.add(n)
        if n==INDEX:index_data=b"".join(indexbuf)
    index_state="not_applicable_metadata" if not weights else "not_declared"
    if weights and INDEX in fs:
        index_state="held"
        if index_data is not None:
            try:
                index=decode(index_data); wm=index["weight_map"]
                if type(wm) is not dict or not wm:raise ValueError("empty map")
                if any(type(v) is not str or v not in weights or v not in valid_files for v in wm.values()) or set(wm.values())!=weights:
                    raise ValueError("index inventory mismatch")
                index_state="verified_mapping"
            except (KeyError,ValueError,TypeError,RecursionError):
                issues.append(dict(file=INDEX,reason="invalid_index_or_shard_inventory"))
    return dict(schema="deepthan0ssnap.shard-audit.v1",receipt_sha256=pin,mode=r["mode"],declared_files=len(fs),
                verified_files=len(valid_files),declared_bytes=total,index_state=index_state,issues=issues,ready=not issues)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("folder",type=Path);p.add_argument("receipt",type=Path)
    p.add_argument("--receipt-sha256",required=True);p.add_argument("--max-bytes",type=int,default=1<<40);a=p.parse_args()
    try:
        with a.receipt.open("rb") as f:b=f.read(2*2**20+1)
        if len(b)>2*2**20:raise ValueError("receipt exceeds 2 MiB")
        r=review(b,a.receipt_sha256,a.folder,a.max_bytes)
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"ShardAudit: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["ready"])
if __name__=="__main__":raise SystemExit(main())
