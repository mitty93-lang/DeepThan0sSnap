"""Check matched saved inference trial groups against a rollout policy."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from tiercompare import run,keys,unique,ID,HEX

ARMS=("serverless","dedicated")
def digest(b):return hashlib.sha256(b).hexdigest()
def integer(v,a,b):
    if type(v) is not int or not a<=v<=b: raise ValueError("integer outside policy bounds")
    return v
def decode(b): return json.loads(b,object_pairs_hook=unique)
def gate(raw, captures):
    policy=decode(raw);keys(policy,"cohorts")
    specs=policy["cohorts"]
    if type(specs) is not list or not 1<=len(specs)<=24: raise ValueError("provide 1–24 cohort rules")
    results=[]; checked=set()
    for spec in specs:
        keys(spec,"id sha256 min_pairs latency_ms max_fail_bps")
        name=spec["id"]; pin=spec["sha256"]
        if type(name) is not str or not ID.fullmatch(name) or name in checked: raise ValueError("invalid or duplicate cohort")
        if type(pin) is not str or not HEX.fullmatch(pin): raise ValueError("invalid capture SHA-256")
        checked.add(name)
        if name not in captures: raise ValueError("a pinned capture is missing")
        data=captures[name]
        if digest(data)!=pin: raise ValueError("capture digest mismatch: "+name)
        minimum=integer(spec["min_pairs"],1,10000)
        for k in ("latency_ms","max_fail_bps"): keys(spec[k],"serverless dedicated")
        raw_obs=decode(data); paired=run(raw_obs)
        report={}
        for arm in ARMS:
            max_latency=integer(spec["latency_ms"][arm],1,3600000)
            max_failure=integer(spec["max_fail_bps"][arm],0,10000)
            fails=sum(not 200<=r["status"]<300 for r in raw_obs[arm])
            stat=paired["arm_statistics"][arm]
            p95=stat["p95_ms"] if stat else None
            flags=[]
            if paired["both_successful"]<minimum: flags.append("insufficient_paired_successes")
            if fails*10000>max_failure*paired["cases"]: flags.append("failure_rate_above_limit")
            if p95 is not None and p95>max_latency: flags.append("paired_p95_above_limit")
            report[arm]=dict(paired_p95_ms=p95,paired_p95_limit_ms=max_latency,failed_requests=fails,
                             failure_rate_bps_exact=str(Fraction(fails*10000,paired["cases"])), failure_rate_limit_bps=max_failure,
                             passes=not flags,flags=flags)
        results.append(dict(id=name,cases=paired["cases"],paired_successes=paired["both_successful"],minimum_pairs=minimum,
                            capture_sha256=pin,arms=report))
    if checked!=set(captures): raise ValueError("capture labels must exactly match declared cohorts")
    return dict(schema="deepthan0ssnap.tier-gate.v1",policy_sha256=digest(raw),
                passes_all_cohorts=[a for a in ARMS if all(c["arms"][a]["passes"] for c in results)],
                cohorts=sorted(results,key=lambda c:c["id"]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path);p.add_argument("--capture",action="append",required=True)
    args=p.parse_args()
    def read(path):
        with Path(path).open("rb") as f: b=f.read(8*2**20+1)
        if len(b)>8*2**20: raise ValueError("capture or policy exceeds 8 MiB")
        return b
    try:
        cap={}; total=0
        if len(args.capture)>24: raise ValueError("too many captures")
        for e in args.capture:
            n,sep,path=e.partition("=")
            if not sep or not path or not ID.fullmatch(n) or n in cap: raise ValueError("invalid or repeated capture label")
            data=read(path); total+=len(data)
            if total>32*2**20:raise ValueError("combined capture size exceeds 32 MiB")
            cap[n]=data
        r=gate(read(args.policy),cap)
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"TierGate: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["passes_all_cohorts"])
if __name__=="__main__":raise SystemExit(main())
