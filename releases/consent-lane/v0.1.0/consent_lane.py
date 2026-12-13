"""ConsentLane: local purpose-specific filtering of consumer-content exports."""
import argparse
from bisect import bisect_right
from collections import Counter,defaultdict
from datetime import datetime,timedelta,timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
TYPES={"prompt","assistant_reply","text_upload","feedback"}
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}",re.ASCII)
DATE=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",re.ASCII)
CAP=4*1024*1024


def obj(x,fields):
    if not isinstance(x,dict) or set(x)!=set(fields.split()):
        raise ValueError("Expected exactly the documented fields.")


def key(x):
    if not isinstance(x,str) or not KEY.fullmatch(x):raise ValueError("Invalid opaque identifier.")
    return x


def time(x):
    if not isinstance(x,str) or not DATE.fullmatch(x):raise ValueError("Use timestamps with seconds and explicit time zone.")
    return datetime.fromisoformat(x.replace("Z","+00:00")).astimezone(timezone.utc)


def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("Duplicate JSON field.")
        d[k]=v
    return d


def parse(raw):
    if len(raw)>CAP:raise ValueError("Input exceeds 4 MiB.")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)


def limit(rows,n):
    if not isinstance(rows,list) or len(rows)>n:raise ValueError("Unexpected list size.")
    return rows


def policy(raw):
    d=parse(raw);obj(d,"id routes");key(d["id"]);routes={}
    for x in limit(d["routes"],100):
        obj(x,"id eligible_types retention_days")
        rid=key(x["id"]);types=limit(x["eligible_types"],len(TYPES));days=x["retention_days"]
        if rid in routes or type(days) is not int or not 1<=days<=3650:
            raise ValueError("Duplicate route or invalid retention period.")
        if any(not isinstance(t,str) or t not in TYPES for t in types) or len(types)!=len(set(types)):
            raise ValueError("Unknown or duplicate content type.")
        routes[rid]=(set(types),days)
    return d["id"],routes


def history(raw,routes):
    out=defaultdict(list);seen=set()
    for e in limit(parse(raw),20000):
        obj(e,"subject route action at")
        s,r,t,key_action=key(e["subject"]),key(e["route"]),time(e["at"]),e["action"]
        if r not in routes or key_action not in ("grant","withdraw") or (s,r,t) in seen:
            raise ValueError("Unknown route, invalid consent action, or ambiguous timestamp.")
        seen.add((s,r,t));out[s,r].append((t,key_action))
    compact={}
    for k,v in out.items():
        dates=[];actions=[]
        for t,a in sorted(v):
            if not actions or a!=actions[-1]:
                dates.append(t);actions.append(a)
        compact[k]=(dates,actions)
    return compact


def audit(raw_policy,raw_history,raw_data,as_of):
    pname,routes=policy(raw_policy)
    h=history(raw_history,routes)
    cutoff=time(as_of);seen=set();results=[];allowed=[];totals=Counter()
    for x in limit(parse(raw_data),10000):
        obj(x,"id subject route kind created_at text")
        rid,sub,route,kind=(key(x[k]) for k in ("id","subject","route","kind"))
        t=time(x["created_at"]); message=x["text"]
        if (rid in seen or kind not in TYPES or not isinstance(message,str) or
                not 0<len(message)<=16000 or "\0" in message or any(0xd800<=ord(c)<=0xdfff for c in message)):
            raise ValueError("Duplicate record, unsupported content type or invalid text.")
        seen.add(rid)
        dates,actions=h.get((sub,route),([],[]))
        event=bisect_right(dates,cutoff)-1
        if route not in routes:state="unknown_route"
        elif t>cutoff:state="future_record"
        elif kind not in routes[route][0]:state="type_excluded"
        elif cutoff-t>=timedelta(days=routes[route][1]):state="expired"
        elif event<0 or actions[event]!="grant":state="no_current_grant"
        elif t<dates[event]:
            # Latest action is a grant, but older content is not automatically re-authorized.
            state="collected_before_current_grant"
        else:
            state="eligible"
            allowed.append({"id":rid,"kind":kind,"text":message})
        results.append({"id":rid,"disposition":state})
        totals[state]+=1
    return {"policy_id":pname,"policy_sha256":sha256(raw_policy).hexdigest(),"as_of":as_of,"purpose":"model_improvement",
            "attribution":ATTR,"dispositions":sorted(results,key=lambda x:x["id"]),"counts":dict(totals)},sorted(allowed,key=lambda x:x["id"])


def read(path):
    with Path(path).open("rb") as f:return f.read(CAP+1)


def export(path,records):
    dest=Path(path).absolute()
    with tempfile.TemporaryDirectory(prefix=".consentlane-",dir=dest.parent) as tmp:
        candidate=Path(tmp)/"allowed.jsonl"
        fd=os.open(candidate,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as f:
            for x in records:
                f.write(json.dumps(x,ensure_ascii=True,sort_keys=True)+"\n")
        os.link(candidate,dest)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("policy","history","records"):p.add_argument(n)
    p.add_argument("--as-of",help="Historical decision replay only; omit for current time.")
    p.add_argument("--write-allowed",help="Write eligible records only, to a new private local file.")
    a=p.parse_args()
    try:
        if a.as_of and a.write_allowed:
            raise ValueError("Historical replay does not produce a content export.")
        at=a.as_of or datetime.now(timezone.utc).isoformat(timespec="seconds")
        report,rows=audit(read(a.policy),read(a.history),read(a.records),at)
        if a.write_allowed:export(a.write_allowed,rows)
    except (OSError,ValueError,TypeError,OverflowError,RecursionError) as e:
        p.exit(2,"consent-lane: "+str(e)+"\n")
    print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":main()
