"""Audit saved canary observations against declared deployment gates."""
from argparse import ArgumentParser
from fractions import Fraction
import json
from pathlib import Path
import re
import sys


def name(s):
    if not isinstance(s,str) or re.fullmatch(r"[A-Za-z0-9_.:/-]{1,120}",s) is None:
        raise ValueError("invalid identifier")
    return s


def n(i,minimum=0,maximum=10**9):
    if type(i) is not int or not minimum<=i<=maximum:
        raise ValueError("count or limit out of range")
    return i


def nrows(x):
    if not isinstance(x,list) or len(x)>1000:
        raise ValueError("expected at most 1,000 windows")
    return x


def audit(data):
    policy=data["policy"]
    expected=(name(policy["region"]),name(policy["model"]),name(policy["version"]))
    gates={}
    for p in nrows(policy["windows"]):
        w=name(p["id"])
        lo,hi=n(p["min_basis_points"],0,10000),n(p["max_basis_points"],0,10000)
        if w in gates or lo>hi:
            raise ValueError("duplicate window or inverted allocation interval")
        gates[w]=(lo,hi,n(p["min_canary"],1),n(p["max_error_basis_points"],0,10000),
                  n(p["max_p95_ms"],1))
    if not gates:
        raise ValueError("no declared windows")
    observed=data["observed"]
    if (name(observed["region"]),name(observed["model"]),name(observed["version"]))!=expected:
        raise ValueError("observed deployment does not match exact declared identity")
    evidence={}
    for r in nrows(observed["windows"]):
        w=name(r["id"])
        if w in evidence:
            raise ValueError("duplicated observation window")
        canary,total,errors=n(r["canary"]),n(r["total"]),n(r["errors"])
        if canary>total or errors>canary:
            raise ValueError("inconsistent window counts")
        p95=None if r["p95_ms"] is None else n(r["p95_ms"],0)
        if not canary and p95 is not None:
            raise ValueError("p95 cannot exist without canary samples")
        evidence[w]=canary,total,errors,p95
    decisions={}
    for w in sorted(set(gates)|set(evidence)):
        g,e=gates.get(w),evidence.get(w)
        if g is None:
            decisions[w]={"findings":["unplanned_observation"]}
            continue
        if e is None:
            decisions[w]={"findings":["missing_observation"]}
            continue
        lo,hi,need,error_cap,latency_cap=g
        c,t,errors,p95=e
        allocation=Fraction(c*10000,t) if t else None
        err=Fraction(errors*10000,c) if c else None
        findings=[]
        if c<need:
            findings.append("insufficient_canary_samples")
        if allocation is None:
            findings.append("missing_exposure")
        elif not lo<=allocation<=hi:
            findings.append("exposure_out_of_range")
        if err is None:
            findings.append("missing_error_rate")
        elif err>error_cap:
            findings.append("error_rate_exceeded")
        if p95 is None:
            findings.append("missing_p95")
        elif p95>latency_cap:
            findings.append("p95_exceeded")
        decisions[w]=dict(findings=findings,canary=c,total=t,p95_ms=p95,errors=errors,
                          observed_basis_points=str(allocation) if allocation is not None else None,
                          error_basis_points=str(err) if err is not None else None)
    held=sum(bool(v["findings"]) for v in decisions.values())
    return dict(region=expected[0],model=expected[1],version=expected[2],windows=decisions,
                held_windows=held,disposition="hold" if held else "pass")


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    args=p.parse_args()
    try:
        with args.snapshot.open("rb") as f:
            raw=f.read(2_000_001)
        if len(raw)>2_000_000:
            raise ValueError("input exceeds 2 MiB")
        report=audit(json.loads(raw))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        print(f"Input error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,indent=2))
    return int(report["disposition"]=="hold")


if __name__=="__main__":
    sys.exit(main())
