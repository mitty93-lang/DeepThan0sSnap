"""Score two saved search rankings against explicit document judgments."""
import argparse
import json
import math
from pathlib import Path
import sys


def identifier(value):
    if not isinstance(value, str) or not value or len(value)>160 or value!=value.strip() or any(ord(c)<32 for c in value):
        raise ValueError("invalid identifier")
    return value


def score(ids, grades, k, ideal):
    if not isinstance(ids,list) or len(ids)>1000:
        raise ValueError("a ranking must be a list of at most 1,000 result IDs")
    seen = set()
    duplicates = []
    unjudged = []
    gains = []
    for rank, doc in enumerate(ids[:k],1):
        identifier(doc)
        if doc in seen:
            duplicates.append(rank)
            gains.append(0)
            continue
        seen.add(doc)
        if doc not in grades:
            unjudged.append(rank)
        gains.append(grades.get(doc,0))
    def dcg(values):
        return sum((2**g-1)/math.log2(i+2) for i,g in enumerate(values))
    positives = sum(g>0 for g in gains)
    all_positives = sum(g>0 for g in grades.values())
    top = next((i for i,g in enumerate(gains,1) if g>0),None)
    valid = not unjudged
    return dict(duplicate_positions=duplicates,unjudged_positions=unjudged,returned=len(gains),
                ndcg=round(dcg(gains)/ideal,8) if valid and ideal else None,
                recall=round(positives/all_positives,8) if valid and all_positives else None,
                reciprocal_rank=(round(1/top,8) if top else 0.0) if valid and all_positives else None)


def compare(data):
    k=data["k"]
    items=data["queries"]
    if type(k) is not int or not 1<=k<=100 or not isinstance(items,list) or not 1<=len(items)<=1000:
        raise ValueError("k must be 1–100, with 1–1,000 queries")
    rows={}
    for row in items:
        q=identifier(row["id"])
        grades=row["judgments"]
        if q in rows or not isinstance(grades,dict) or not 1<=len(grades)<=10000:
            raise ValueError("duplicate query or invalid judgment set")
        for name,g in grades.items():
            identifier(name)
            if type(g) is not int or not 0<=g<=3:
                raise ValueError("relevance grades must be 0–3")
        ideal=sum((2**g-1)/math.log2(i+2) for i,g in enumerate(sorted(grades.values(),reverse=True)[:k]))
        left=score(row["baseline"],grades,k,ideal)
        right=score(row["candidate"],grades,k,ideal)
        both=left["ndcg"] is not None and right["ndcg"] is not None
        rows[q]=dict(baseline=left,candidate=right,
                     ndcg_delta=round(right["ndcg"]-left["ndcg"],8) if both else None)
    ordered=dict(sorted(rows.items()))
    deltas=[v["ndcg_delta"] for v in ordered.values() if v["ndcg_delta"] is not None]
    mean=round(math.fsum(deltas)/len(deltas),8) if deltas else None
    return dict(k=k,queries=ordered,paired_queries=len(deltas),total_queries=len(ordered),
                mean_paired_ndcg_delta=mean,disposition="pass" if len(deltas)==len(ordered) else "hold")


def strict_object(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate JSON object key")
        out[k]=v
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("review",type=Path)
    opts=p.parse_args()
    try:
        with opts.review.open("rb") as f:
            raw=f.read(4_000_001)
        if len(raw)>4_000_000:
            raise ValueError("snapshot exceeds 4 MB")
        result=compare(json.loads(raw,object_pairs_hook=strict_object))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as exc:
        print(f"Input error: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["disposition"]=="hold")


if __name__=="__main__":
    sys.exit(main())
