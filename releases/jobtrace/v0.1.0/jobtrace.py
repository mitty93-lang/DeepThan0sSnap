"""Turn one or two saved Hugging Face Jobs inspections into a local review report."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import sys

STAGES={"SCHEDULING","RUNNING","COMPLETED","CANCELED","ERROR","DELETED"}
DONE={"COMPLETED","CANCELED","ERROR","DELETED"}
STAMP=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[ T][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
ID=re.compile(r"[A-Za-z0-9_-]{1,128}")

def unique(seq):
    d={}
    for k,v in seq:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d

def instant(x):
    if not isinstance(x,str) or not STAMP.fullmatch(x):raise ValueError("expected ISO timestamp with timezone")
    return datetime.fromisoformat(x.removesuffix("Z")+"+00:00" if x.endswith("Z") else x).astimezone(timezone.utc)

def elapsed(a,b):
    d=b-a
    return (d.days*86400+d.seconds)*1000000+d.microseconds

def read(raw):
    if len(raw)>8<<20:raise ValueError("snapshot over 8 MiB")
    d=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if not isinstance(d,list) or len(d)>10000:raise ValueError("expected list of up to 10,000 jobs")
    rows={}
    for x in d:
        if not isinstance(x,dict) or not isinstance(x.get("id"),str) or not ID.fullmatch(x["id"]):
            raise ValueError("invalid job ID")
        ident=hashlib.sha256(x["id"].encode("ascii")).hexdigest()
        if ident in rows:raise ValueError("duplicate job ID")
        status=x.get("status")
        if not isinstance(status,dict) or not isinstance(status.get("stage"),str):
            raise ValueError("missing status stage")
        stage=status["stage"]
        if stage not in STAGES:stage="UNKNOWN"
        events={k:instant(x[k]) if x.get(k) is not None else None for k in ("created_at","started_at","finished_at")}
        made,started,finished=events.values()
        if made is None:raise ValueError("missing created_at")
        if (started is not None and started<made) or (finished is not None and finished<(started or made)):
            raise ValueError("job timestamps are out of order")
        flags=[]
        if stage=="UNKNOWN":flags.append("unknown_stage")
        if stage=="RUNNING" and started is None:flags.append("started_at_unavailable")
        if stage in DONE and finished is None:flags.append("finished_at_unavailable")
        if stage in {"SCHEDULING","RUNNING"} and finished is not None:flags.append("nonterminal_with_finish")
        rows[ident]=dict(stage=stage,queue_microseconds=elapsed(made,started) if started is not None else None,
                         run_microseconds=elapsed(started,finished) if started is not None and finished is not None else None, flags=flags)
    return rows

def report(current,earlier=None):
    a=read(current)
    info=dict(schema="deepthan0ssnap.jobtrace.v1",current_sha256=hashlib.sha256(current).hexdigest(),
              stages=dict(sorted(Counter(x["stage"] for x in a.values()).items())),
              jobs=[dict(job_key=k,**a[k]) for k in sorted(a)])
    if earlier is not None:
        b=read(earlier)
        out=[]
        for k in sorted(a.keys()|b.keys()):
            old=b[k]["stage"] if k in b else None
            new=a[k]["stage"] if k in a else None
            if old!=new:
                change="added" if k not in b else "not_in_current_export" if k not in a else "stage_changed"
                out.append(dict(job_key=k,before=old,after=new,change=change))
        info.update(earlier_sha256=hashlib.sha256(earlier).hexdigest(),changes=out)
    return info

def bounded(p):
    with p.open("rb") as f:return f.read((8<<20)+1)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("current",type=Path)
    p.add_argument("--earlier",type=Path)
    a=p.parse_args()
    try:r=report(bounded(a.current),bounded(a.earlier) if a.earlier else None)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Snapshot rejected: {exc}",file=sys.stderr);return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return 0
if __name__=="__main__":sys.exit(main())
