"""Preflight saved reasoning-budget requests against pinned local declarations."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import re
import sys


def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r"[A-Za-z0-9_./:@-]{1,120}",x):
        raise ValueError("invalid identifier")
    return x


def tokens(n, lo=0):
    if type(n) is not int or not lo<=n<=10**7:
        raise ValueError("token limits must be bounded integers")
    return n


def verify(policy, manifest):
    profiles={}
    rows=policy["profiles"]
    if not isinstance(rows,list) or not 1<=len(rows)<=1000:
        raise ValueError("policy needs 1–1,000 profiles")
    for p in rows:
        key=(ident(p["model"]), ident(p["revision"]), ident(p["mode"]))
        if key in profiles:
            raise ValueError("duplicate profile")
        minimum, maximum=tokens(p["min_think"]),tokens(p["max_think"])
        floor, cap=tokens(p["min_final"],1),tokens(p["max_output"],1)
        if minimum>maximum or maximum+floor>cap or (key[2]=="off" and maximum!=0):
            raise ValueError("incoherent thinking/output policy")
        profiles[key]=minimum,maximum,floor,cap
    if not isinstance(manifest["requests"],list) or not 1<=len(manifest["requests"])<=10000:
        raise ValueError("manifest needs 1–10,000 requests")
    seen=set()
    results=[]
    for row in manifest["requests"]:
        req=ident(row["id"])
        if req in seen:
            raise ValueError("duplicate request")
        seen.add(req)
        key=ident(row["model"]),ident(row["revision"]),ident(row["mode"])
        think, output=tokens(row["think"]),tokens(row["output"],1)
        issues=[]
        if key not in profiles:
            issues.append("undeclared_exact_profile")
        else:
            low,high,floor,cap=profiles[key]
            if not low<=think<=high: issues.append("thinking_outside_declared_range")
            if output>cap: issues.append("output_above_declared_cap")
            if output-think<floor: issues.append("insufficient_final_headroom")
        results.append(dict(id=req,model=key[0],revision=key[1],mode=key[2],
                            allocated_final_headroom=output-think,issues=issues,
                            status="hold" if issues else "pass"))
    results.sort(key=lambda x:x["id"])
    held=sum(r["status"]=="hold" for r in results)
    return dict(disposition="hold" if held else "pass",held=held,requests=results)


def strict(pairs):
    o={}
    for k,v in pairs:
        if k in o:
            raise ValueError("duplicate JSON key")
        o[k]=v
    return o


def read(path):
    with path.open("rb") as f:
        data=f.read(3_000_001)
    if len(data)>3_000_000:
        raise ValueError("input exceeds 3 MB")
    return data


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path)
    p.add_argument("manifest",type=Path)
    p.add_argument("--policy-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.policy)
        digest=hashlib.sha256(raw).hexdigest()
        if digest!=a.policy_sha256.lower():
            raise ValueError("policy SHA-256 does not match")
        report=verify(json.loads(raw,object_pairs_hook=strict),
                      json.loads(read(a.manifest),object_pairs_hook=strict))
    except (OSError,ValueError,KeyError,TypeError,RecursionError) as exc:
        print(f"Input error: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(dict(report,policy_sha256=digest),sort_keys=True,indent=2))
    return int(report["held"]!=0)


if __name__=="__main__":
    sys.exit(main())
