"""Propose nonoverlapping human review windows without scheduling anything."""
import argparse
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime,timezone
import json
from pathlib import Path
import re

ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}\Z")
TS=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")


def stamp(v):
    if not isinstance(v,str) or not TS.fullmatch(v):
        raise ValueError("expected UTC timestamp YYYY-MM-DDTHH:MM:SSZ")
    return datetime.fromisoformat(v[:-1]).replace(tzinfo=timezone.utc)


def person(v):
    if not isinstance(v,str) or not ID.fullmatch(v):
        raise ValueError("invalid reviewer or appointment ID")
    return v


def block(row,fields):
    if not isinstance(row,dict) or set(row)!=fields:
        raise ValueError("unexpected or missing row fields")
    a,b=stamp(row["start"]),stamp(row["end"])
    if not a<b:
        raise ValueError("empty or reversed interval")
    return person(row["reviewer"]),a,b


def merge(intervals):
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    return merged


def optimal(candidates):
    # Input item: (begin UTC, end UTC, declared priority, appointment ID).
    ordered=sorted(candidates,key=lambda row:(row[1],row[0],row[3]))
    ends=[z[1] for z in ordered]
    states=[(0,())]
    def prefer(a,b):
        ka,kb=(a[0],len(a[1])),(b[0],len(b[1]))
        return a if ka>kb or (ka==kb and a[1]<b[1]) else b
    for i,(begin,_,v,k) in enumerate(ordered):
        previous=states[bisect_right(ends,begin,0,i)]
        with_current=(previous[0]+v,previous[1]+(k,))
        states.append(prefer(with_current,states[-1]))
    return states[-1]


def make(d):
    if not isinstance(d,dict) or set(d)!={"availability","appointments"}:
        raise ValueError("expected availability and appointments")
    if any(not isinstance(d[k],list) or len(d[k])>1200 for k in d) or not d["appointments"]:
        raise ValueError("up to 1200 availability blocks and 1–1200 appointments")
    slots=defaultdict(list)
    for row in d["availability"]:
        who,a,b=block(row,{"reviewer","start","end"})
        slots[who].append((a,b))
    slots={k:merge(v) for k,v in slots.items()}
    pending=defaultdict(list)
    seen={}
    excluded=[]
    for row in d["appointments"]:
        who,a,b=block(row,{"id","reviewer","start","end","priority"})
        k,w=person(row["id"]),row["priority"]
        if k in seen or type(w)!=int or not 0<=w<=1000000:
            raise ValueError("invalid priority or repeated appointment")
        seen[k]=row
        if who not in slots:
            excluded.append({"id":k,"reason":"no_declared_availability"})
        elif not any(x<=a and b<=y for x,y in slots[who]):
            excluded.append({"id":k,"reason":"outside_availability"})
        else:
            pending[who].append((a,b,w,k))
    reports=[]
    for who,items in sorted(pending.items()):
        score,choice=optimal(items)
        keep=set(choice)
        reports.append({"reviewer":who,"priority_total":score,"proposed":[seen[k] for k in choice]})
        chosen=[item for item in items if item[3] in keep]
        for a,b,_,k in items:
            if k not in keep:
                overlaps=sorted(v for x,y,_,v in chosen if x<b and a<y)
                excluded.append({"id":k,"reason":"overlaps_selected_plan","conflicts_with":overlaps})
    return {"proposed_reviewers":reports, "excluded":sorted(excluded,key=lambda e:e["id"]),
            "proposed_count":sum(len(r["proposed"]) for r in reports),
            "proposed_priority":sum(r["priority_total"] for r in reports)}


def no_duplicate(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("repeated JSON key")
        d[k]=v
    return d


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("worksheet",type=Path)
    a=p.parse_args()
    try:
        with a.worksheet.open("rb") as f:
            b=f.read(524289)
        if len(b)>524288:
            raise ValueError("worksheet exceeds 512 KiB")
        print(json.dumps(make(json.loads(b.decode("utf-8"),object_pairs_hook=no_duplicate)),indent=2,sort_keys=True))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"review plan error: {e}\n")


if __name__=="__main__":
    main()
