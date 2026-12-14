"""Compare saved provider metadata to an exact pinned RouteProof plan."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def ident(x):
    if not isinstance(x,str) or re.fullmatch(r"[A-Za-z0-9_./:@-]{1,120}",x) is None:
        raise ValueError("bad opaque ID")
    return x


def compare(plan,record):
    if plan["schema"]!="deepthan0ssnap.routeproof.v1" or plan["mode"]!="draft_from_declared_snapshot":
        raise ValueError("not a supported RouteProof plan")
    selected=plan["request_fragment"]["provider"]
    allow=selected["only"]
    order=selected["order"]
    if not isinstance(allow,list) or not isinstance(order,list) or not 1<=len(allow)<=128:
        raise ValueError("bad provider set")
    allow=[ident(x) for x in allow]
    order=[ident(x) for x in order]
    if set(allow)!=set(order) or len(set(allow))!=len(allow) or len(set(order))!=len(order):
        raise ValueError("inconsistent review plan")
    expected=ident(plan["model"])
    rows=record["receipts"]
    if not isinstance(rows,list) or not 1<=len(rows)<=5000:
        raise ValueError("provide 1–5,000 metadata receipts")
    report={}
    counts={"preferred":0,"permitted_alternative":0,"hold":0,"no_success":0}
    for row in rows:
        key=ident(row["id"])
        if key in report: raise ValueError("duplicate receipt ID")
        state=row["status"]
        if state not in ("success","failed"): raise ValueError("bad receipt status")
        provider=row.get("served_provider")
        model=row.get("served_model")
        if provider is not None: ident(provider)
        if model is not None: ident(model)
        findings=[]
        if state=="failed":
            if provider is not None or model is not None:
                findings.append("failed_row_has_served_identity")
            kind="no_success"
        else:
            if provider is None or model is None:
                findings.append("served_identity_missing")
            if provider is not None and provider not in allow:
                findings.append("provider_outside_declared_list")
            if model is not None and model!=expected:
                findings.append("served_model_mismatch")
            kind="preferred" if provider==order[0] else "permitted_alternative"
        if findings: kind="hold"
        counts[kind]+=1
        report[key]=dict(classification=kind,findings=findings)
    return dict(status="hold" if counts["hold"] or counts["no_success"] else "pass",
                counts=counts,findings={k:report[k] for k in sorted(report)})


def unique(pairs):
    o={}
    for k,v in pairs:
        if k in o: raise ValueError("duplicate JSON property")
        o[k]=v
    return o


def read(p):
    with p.open("rb") as f: raw=f.read(2_000_001)
    if len(raw)>2_000_000: raise ValueError("input exceeds 2 MB")
    return raw


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("receipts",type=Path)
    p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.plan)
        if sha256(raw).hexdigest()!=a.plan_sha256.lower(): raise ValueError("plan SHA-256 mismatch")
        r=compare(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.receipts),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print("Input error: malformed metadata, wrong plan digest, or unreadable input.",file=sys.stderr)
        return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["status"]=="hold")


if __name__=="__main__":
    sys.exit(main())
