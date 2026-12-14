"""Inspect local SafeTensors headers and reconcile a model's shard index."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct

WIDTH={"BOOL":1,"I8":1,"U8":1,"F8_E5M2":1,"F8_E4M3":1,"I16":2,"U16":2,"F16":2,"BF16":2,
       "I32":4,"U32":4,"F32":4,"I64":8,"U64":8,"F64":8}
SHARD=re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,199}\.safetensors\Z")
MAX_HEADER=16*1024*1024


def pairs(raw):
    result={}
    for k,v in raw:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def parse(b):
    return json.loads(b.decode("utf-8"),object_pairs_hook=pairs)


def natural(x):
    return type(x) is int and 0<=x<2**63


def shard_file(path,need_hash=False):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{path.name}: expected ordinary shard file")
    with path.open("rb") as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise ValueError(f"{path.name}: expected regular file")
        word=f.read(8)
        if len(word)!=8:
            raise ValueError(f"{path.name}: missing header length")
        length=struct.unpack("<Q",word)[0]
        size=st.st_size
        if not 2<=length<=MAX_HEADER or 8+length>size:
            raise ValueError(f"{path.name}: invalid header length")
        text=f.read(length)
        if not text.startswith(b"{"):
            raise ValueError(f"{path.name}: expected a JSON object header")
        obj=parse(text.rstrip(b" "))
        if not isinstance(obj,dict) or len(obj)>100001:
            raise ValueError(f"{path.name}: invalid tensor table")
        metadata=obj.pop("__metadata__",{})
        if not isinstance(metadata,dict) or any(not isinstance(v,str) for v in metadata.values()):
            raise ValueError(f"{path.name}: metadata must map strings to strings")
        payload=size-8-length
        ranges=[]
        names=set()
        types=Counter()
        element_count=0
        for name,t in obj.items():
            if not name or len(name)>512 or any(ord(c)<32 for c in name) or not isinstance(t,dict) or set(t)!={"shape","dtype","data_offsets"}:
                raise ValueError(f"{path.name}: malformed tensor descriptor")
            shape,dtype,off=(t[k] for k in ("shape","dtype","data_offsets"))
            if not isinstance(dtype,str) or dtype not in WIDTH:
                raise ValueError(f"{path.name}: dtype is not supported by this inspector")
            if not isinstance(shape,list) or len(shape)>32 or any(not natural(x) for x in shape):
                raise ValueError(f"{path.name}: invalid shape")
            if not isinstance(off,list) or len(off)!=2 or any(not natural(x) for x in off):
                raise ValueError(f"{path.name}: invalid data offsets")
            a,b=off
            elements=math.prod(shape)
            if not 0<=a<=b<=payload or b-a!=elements*WIDTH[dtype]:
                raise ValueError(f"{path.name}: shape and data length disagree")
            if a!=b:
                ranges.append((a,b))
            names.add(name)
            element_count+=elements
            types[dtype]+=b-a
        cursor=0
        for a,b in sorted(ranges):
            if a!=cursor:
                raise ValueError(f"{path.name}: tensor byte ranges overlap or leave a gap")
            cursor=b
        if cursor!=payload:
            raise ValueError(f"{path.name}: unindexed payload bytes")
        out={"file":path.name,"file_bytes":size,"tensor_bytes":payload,"count":len(names),
             "elements":element_count,"bytes_by_dtype":dict(sorted(types.items()))}
        if need_hash:
            f.seek(0)
            out["sha256"]=hashlib.file_digest(f,"sha256").hexdigest()
        after=os.fstat(f.fileno())
        if (st.st_size,st.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):
            raise ValueError(f"{path.name}: file changed during inspection")
        return names,out


def load_index(path):
    with path.open("rb") as f:
        b=f.read(MAX_HEADER+1)
    if len(b)>MAX_HEADER:
        raise ValueError("index exceeds 16 MiB")
    data=parse(b)
    if not isinstance(data,dict) or not isinstance(data.get("weight_map"),dict) or not data["weight_map"] or len(data["weight_map"])>200000:
        raise ValueError("expected a nonempty weight_map with at most 200000 entries")
    w=data["weight_map"]
    if any(not isinstance(v,str) or not SHARD.fullmatch(v) for v in w.values()):
        raise ValueError("index contains a nonportable shard name")
    metadata=data.get("metadata",{})
    if not isinstance(metadata,dict):
        raise ValueError("invalid index metadata")
    size=metadata.get("total_size")
    if "total_size" in metadata and not natural(size):
        raise ValueError("invalid index total_size")
    return w,size


def inspect(root,index=None,need_hash=False):
    if index:
        expected,size=load_index(index)
        files=sorted(set(expected.values()))
    else:
        expected,size=None,None
        files=sorted(path.name for path in root.iterdir() if path.suffix==".safetensors")
    if not 1<=len(files)<=256 or any(not SHARD.fullmatch(name) for name in files):
        raise ValueError("expected 1–256 root-level portable .safetensors names")
    reports=[]
    seen={}
    for name in files:
        names,detail=shard_file(root/name,need_hash)
        for t in names:
            if t in seen:
                raise ValueError("tensor name occurs in multiple shards")
            seen[t]=name
            if len(seen)>200000:
                raise ValueError("checkpoint exceeds 200000 tensors")
        reports.append(detail)
    actual=sum(r["tensor_bytes"] for r in reports)
    problems=[]
    if expected is not None:
        for key,group in [("index_missing_tensor",seen.keys()-expected.keys()),
                          ("index_names_missing_tensor",expected.keys()-seen.keys()),
                          ("wrong_shard",{k for k in expected.keys()&seen.keys() if expected[k]!=seen[k]})]:
            if group:
                problems.append({"reason":key,"count":len(group),"first_names":sorted(group)[:20]})
    if size is not None and size!=actual:
        problems.append({"reason":"index_total_size_mismatch","declared":size,"actual":actual})
    return {"matches":not problems,"index_checked":expected is not None,
            "tensor_count":len(seen),"payload_bytes":actual,"shards":reports,"problems":problems}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--index",type=Path)
    p.add_argument("--hash",action="store_true",help="stream SHA-256 over every shard without interpreting payload")
    a=p.parse_args()
    try:
        r=inspect(a.root,a.index,a.hash)
        print(json.dumps(r,indent=2,sort_keys=True))
        return int(not r["matches"])
    except (OSError,ValueError,RecursionError,OverflowError) as e:
        p.exit(2,f"checkpoint error: {e}\n")


if __name__=="__main__":
    raise SystemExit(main())
