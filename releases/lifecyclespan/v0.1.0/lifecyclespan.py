"""Audit whole-horizon coverage of saved direct model lifecycle records."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def token(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,120}",x):
        raise ValueError("invalid lifecycle identifier")
    return x


def utc(s):
    if not isinstance(s,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",s):
        raise ValueError("use second-precision ISO UTC with Z")
    return datetime.fromisoformat(s[:-1]).replace(tzinfo=timezone.utc)


def fmt(d):
    return d.isoformat().replace("+00:00","Z")


def horizon(routes, contract):
    if not isinstance(routes,list) or len(routes)>10000:
        raise ValueError("expected at most 10,000 route records")
    identity=tuple(token(contract[k]) for k in ("provider","scope","model"))
    begin,end=utc(contract["from"]),utc(contract["until"])
    if begin>=end:
        raise ValueError("inverted review horizon")
    selected=[]
    for r in routes:
        if tuple(token(r[k]) for k in ("provider","scope","model"))!=identity:
            continue
        a,b=utc(r["from"]),utc(r["until"])
        if a>=b: raise ValueError("inverted lifecycle period")
        state=r["state"]
        if state not in ("active","alias","retired"):
            raise ValueError("unsupported lifecycle state")
        snap=token(r["snapshot"]) if state=="active" else None
        src=r["source"]
        if not isinstance(src,str) or not 0<len(src)<=500 or any(not c.isprintable() for c in src):
            raise ValueError("invalid provenance")
        selected.append((a,b,state,snap,src))
    selected.sort()
    for one,two in zip(selected,selected[1:]):
        if one[1]>two[0]:
            raise ValueError("overlapping lifecycle periods")
    cursor=begin
    windows=[]
    switches=[]
    seconds={key:0 for key in ("active","gap","alias","retired")}
    last=None
    def add(a,b,state,snap=None,source=None):
        nonlocal last
        d=int((b-a).total_seconds())
        windows.append(dict(start=fmt(a),end=fmt(b),state=state,
                            duration_seconds=d,snapshot=snap,evidence=source))
        seconds[state]+=d
        if state=="active" and last is not None and last!=snap:
            switches.append(dict(at=fmt(a),previous=last,next=snap))
        last=snap if state=="active" else None
    for a,b,state,snap,src in selected:
        if b<=begin or a>=end: continue
        lo,hi=max(a,begin),min(b,end)
        if lo>cursor:
            add(cursor,lo,"gap")
        add(lo,hi,state,snap,src)
        cursor=hi
    if cursor<end:
        add(cursor,end,"gap")
    return dict(provider=identity[0],scope=identity[1],model=identity[2],
                horizon_seconds=int((end-begin).total_seconds()),
                durations_seconds=seconds,windows=windows,active_snapshot_handoffs=switches,
                disposition="pass" if not any(seconds[k] for k in ("gap","alias","retired")) else "hold")


def read(path):
    with path.open("rb") as f:
        raw=f.read(3_000_001)
    if len(raw)>3_000_000: raise ValueError("input exceeds 3 MB")
    return raw


def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate JSON key")
        d[k]=v
    return d


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("routes",type=Path)
    p.add_argument("horizon",type=Path)
    p.add_argument("--routes-sha256",required=True)
    opts=p.parse_args()
    try:
        raw=read(opts.routes)
        digest=sha256(raw).hexdigest()
        if digest!=opts.routes_sha256.lower(): raise ValueError("route ledger digest mismatch")
        result=horizon(json.loads(raw,object_pairs_hook=strict),
                       json.loads(read(opts.horizon),object_pairs_hook=strict))
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as e:
        print(f"Input error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(dict(result,routes_sha256=digest),sort_keys=True,indent=2))
    return int(result["disposition"]=="hold")


if __name__=="__main__":
    sys.exit(main())
