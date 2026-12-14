"""VersionRoute: resolve operator-approved model identifiers at a recorded time."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
CAP=4*1024*1024
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._/-]{0,95}",re.ASCII)
TS=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",re.ASCII)
BASE={"provider","scope","model","from","until","state","source"}


def key(x):
    if not isinstance(x,str) or not ID.fullmatch(x) or any(a in ("",".","..") for a in x.split("/")):
        raise ValueError("Expected a model, scope, provider or feature identifier.")
    return x


def time(x):
    if not isinstance(x,str) or not TS.fullmatch(x):raise ValueError("Use a timestamp with seconds and explicit time zone.")
    return datetime.fromisoformat(x.replace("Z","+00:00")).astimezone(timezone.utc)


def source(x):
    if not isinstance(x,str) or len(x)>600 or any(c.isspace() for c in x):
        raise ValueError("Invalid source documentation URL.")
    u=urlsplit(x)
    if u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None or u.port not in (None,443):
        raise ValueError("Use public HTTPS source links with no user information.")
    return x


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate JSON member.")
        d[k]=v
    return d


def keys(values,needed=False):
    if not isinstance(values,list) or len(values)>50 or (needed and not values):
        raise ValueError("Unexpected list size.")
    out=set(map(key,values))
    if len(out)!=len(values):raise ValueError("Duplicate list value.")
    return out


def parse(raw):
    if len(raw)>CAP:raise ValueError("Input exceeds 4 MiB.")
    return json.loads(raw.decode(),object_pairs_hook=unique)


def catalogue(raw):
    d=parse(raw)
    if not isinstance(d,list) or not 1<=len(d)<=10000:raise ValueError("Catalogue requires 1–10,000 dated records.")
    index=defaultdict(list)
    for r in d:
        if not isinstance(r,dict) or not BASE<=set(r):raise ValueError("Incomplete route.")
        k=tuple(key(r[x]) for x in ("provider","scope","model"))
        a,b=time(r["from"]),time(r["until"])
        source(r["source"])
        if a>=b:raise ValueError("Route window must have positive duration.")
        state=r["state"]
        if state=="active" and set(r)==BASE|{"snapshot","protocols","features"}:
            key(r["snapshot"]);keys(r["protocols"],True);keys(r["features"])
        elif state=="alias" and set(r)==BASE|{"target"}:
            if k[2]==key(r["target"]):raise ValueError("An alias cannot target itself.")
        elif state=="retired" and set(r) in (BASE,BASE|{"approved_replacement"}):
            if "approved_replacement" in r and k[2]==key(r["approved_replacement"]):
                raise ValueError("A retired model cannot recommend itself.")
        else:raise ValueError("Route record fields must match its state.")
        index[k].append((a,b,r))
    for values in index.values():
        values.sort(key=lambda r:r[0])
        if any(y[0]<x[1] for x,y in zip(values,values[1:])):raise ValueError("Overlapping route windows.")
    return {k:([a for a,_,_ in values],values) for k,values in index.items()}


def lookup(index,provider,scope,model,at,protocol,features,allow_replacement):
    path=[]
    visited=set()
    used_replacement=False
    while len(path)<32:
        starts,rows=index.get((provider,scope,model),([],[]))
        i=bisect_right(starts,at)-1
        row=rows[i][2] if i>=0 and at<rows[i][1] else None
        if row is None:return {"status":"not_documented","model":model,"trail":path}
        if model in visited:return {"status":"alias_cycle","model":model,"trail":path}
        visited.add(model)
        state=row["state"]
        path.append({"model":model,"state":state,"source":row["source"],"from":row["from"],"until":row["until"]})
        if state=="alias":
            model=row["target"]
        elif state=="retired":
            if allow_replacement and not used_replacement and row.get("approved_replacement"):
                used_replacement=True;model=row["approved_replacement"]
            else:return {"status":"retired","model":model,"trail":path,"approved_replacement":row.get("approved_replacement")}
        else:
            missing=sorted(features-set(row["features"]))
            if protocol not in row["protocols"] or missing:
                return {"status":"incompatible","model":model,"snapshot":row["snapshot"],"trail":path,
                        "protocol_supported":protocol in row["protocols"],"missing_features":missing}
            return {"status":"ready","model":model,"snapshot":row["snapshot"],"trail":path,
                    "uses_approved_replacement":used_replacement}
    return {"status":"chain_limit","model":model,"trail":path}


def audit(c,r):
    index=catalogue(c); requests=parse(r)
    if not isinstance(requests,list) or not 1<=len(requests)<=5000:raise ValueError("Supply 1–5,000 request records.")
    out=[];ids=set();size=0
    for q in requests:
        if not isinstance(q,dict) or set(q)!={"id","provider","scope","model","at","protocol","features","allow_replacement"}:
            raise ValueError("Request must use exactly the documented fields.")
        rid=key(q["id"]);p,s,m,k=(key(q[f]) for f in ("provider","scope","model","protocol"))
        if rid in ids or type(q["allow_replacement"]) is not bool:raise ValueError("Duplicate request ID or invalid replacement option.")
        ids.add(rid)
        decision=lookup(index,p,s,m,time(q["at"]),k,keys(q["features"]),q["allow_replacement"])
        out.append({"id":rid,"requested":m,"provider":p,"scope":s,"at":q["at"],**decision})
        size+=len(json.dumps(out[-1],ensure_ascii=True))
        if size>10*1024*1024:raise ValueError("Result exceeds 10 MiB; split the request batch.")
    return {"schema":"deepthan0ssnap.version-route.v1","attribution":ATTR,
            "catalogue_sha256":sha256(c).hexdigest(),"requests_sha256":sha256(r).hexdigest(),
            "ready":sum(x["status"]=="ready" for x in out),"results":out}


def raw(path):
    with Path(path).open("rb") as f:return f.read(CAP+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalogue");p.add_argument("requests")
    a=p.parse_args()
    try:d=audit(raw(a.catalogue),raw(a.requests))
    except (OSError,ValueError,TypeError,OverflowError,RecursionError) as e:
        p.exit(2,"version-route: "+str(e)+"\n")
    print(json.dumps(d,sort_keys=True,indent=2))
    return int(d["ready"]!=len(d["results"]))


if __name__=="__main__":
    raise SystemExit(main())
