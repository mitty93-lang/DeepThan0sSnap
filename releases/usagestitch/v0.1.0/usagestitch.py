"""Reconcile independently pinned overlapping standalone usage exports."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from service_receipt import load, reconcile, read_file
SHA=re.compile(r"[a-f0-9]{64}")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
FIELDS=set("id provider service at endpoint quantity successful".split())

def digest(blob): return hashlib.sha256(blob).hexdigest()

def stitch(plan, segments, tariffs, statement):
    spec=load(plan)
    if type(spec) is not dict or set(spec)!={"segments"} or type(spec["segments"]) is not list or not 1<=len(spec["segments"])<=32:
        raise ValueError("plan must contain 1–32 ordered segment declarations")
    declared={}
    for r in spec["segments"]:
        if (type(r) is not dict or set(r)!={"label","sha256"} or not isinstance(r["label"],str)
            or not NAME.fullmatch(r["label"]) or not isinstance(r["sha256"],str) or not SHA.fullmatch(r["sha256"])):
            raise ValueError("invalid label or SHA-256 in plan")
        if r["label"] in declared: raise ValueError("duplicate plan label")
        declared[r["label"]]=r["sha256"]
    if set(segments)!=set(declared): raise ValueError("provided segment labels must exactly match the plan")
    unique={}; unique_bytes={}; provenance={}; segment_receipts={}; total=0
    for name,pin in sorted(declared.items()):
        data=segments[name]
        observed=digest(data)
        if observed!=pin: raise ValueError("segment digest mismatch: "+name)
        rows=load(data)
        if type(rows) is not list or len(rows)>25000: raise ValueError("a segment must contain up to 25,000 usage rows")
        total+=len(rows)
        if total>50000: raise ValueError("total segment rows exceed 50,000")
        seen=set()
        for row in rows:
            if (type(row) is not dict or set(row)!=FIELDS or not isinstance(row["id"],str)
                or not NAME.fullmatch(row["id"])):
                raise ValueError("invalid standalone event shape")
            i=row["id"]
            if i in seen: raise ValueError("within-segment duplicate: "+name+"/"+i)
            seen.add(i)
            encoded=json.dumps(row,separators=(",",":"),sort_keys=True,allow_nan=False)
            if i in unique and unique_bytes[i]!=encoded:
                raise ValueError("conflicting overlap for event: "+i)
            unique[i]=row
            unique_bytes[i]=encoded
            provenance.setdefault(i,[]).append(name)
        segment_receipts[name]={"sha256":observed,"rows":len(rows)}
    if not unique: raise ValueError("no captured events to reconcile")
    joined=json.dumps([unique[k] for k in sorted(unique)],separators=(",",":"),sort_keys=True).encode()
    out=reconcile(tariffs,joined,statement)
    return {"schema":"deepthan0ssnap.usage-stitch.v1","plan_sha256":digest(plan),
        "segment_receipts":segment_receipts,"observations":total,"unique_events":len(unique),
        "duplicates_removed":total-len(unique),"event_sources":provenance,"reconciliation":out}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("plan","tariffs","statement"): p.add_argument(k,type=Path)
    p.add_argument("--segment",action="append",required=True,help="label=path; repeat for every plan entry")
    a=p.parse_args()
    try:
        segment_paths={}
        for s in a.segment:
            label,sep,path=s.partition("=")
            if not sep or not path or label in segment_paths or not NAME.fullmatch(label): raise ValueError("invalid or duplicate label in --segment")
            segment_paths[label]=Path(path)
        if len(segment_paths)>32: raise ValueError("too many segments")
        segments={}
        size=0
        for label,path in segment_paths.items():
            data=read_file(path)
            size+=len(data)
            if size>32*1024*1024: raise ValueError("combined segment size exceeds 32 MiB")
            segments[label]=data
        result=stitch(read_file(a.plan),segments,read_file(a.tariffs),read_file(a.statement))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError) as e:
        p.exit(2,"UsageStitch: "+str(e)+"\n")
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(not result["reconciliation"]["reconciled"])

if __name__=="__main__": raise SystemExit(main())
