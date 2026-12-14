"""Check offline model registry compatibility before a catalogue rollout."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from registrycover import parse_models,parse_jobs,excludes,ident

def pairs(xs):
    d={}
    for k,v in xs:
        if k in d: raise ValueError("duplicate JSON key: "+k)
        d[k]=v
    return d

def decode(b): return json.loads(b,object_pairs_hook=pairs)
def sha(b): return hashlib.sha256(b).hexdigest()
def shape(x,fields):
    if type(x) is not dict or set(x)!=set(fields.split()): raise ValueError("expected fields: "+fields)
def verify(old,new,work,pin):
    p=decode(pin)
    shape(p,"before_sha256 candidate_sha256 workloads_sha256 requirements")
    for name,blob in (("before_sha256",old),("candidate_sha256",new),("workloads_sha256",work)):
        if not isinstance(p[name],str) or not re.fullmatch("[a-f0-9]{64}",p[name]) or p[name]!=sha(blob):
            raise ValueError("unmatched input digest: "+name)
    before,after,jobs=parse_models(decode(old)),parse_models(decode(new)),parse_jobs(decode(work))
    limits=p["requirements"]
    if type(limits) is not dict or set(limits)!=set(jobs): raise ValueError("requirements must match every workload exactly")
    report=[]
    for j,need in sorted(jobs.items()):
        spec=limits[j];shape(spec,"minimum retain")
        n,retain=spec["minimum"],spec["retain"]
        if type(n) is not int or not 1<=n<=2000 or type(retain) is not list or len(retain)>100:
            raise ValueError("invalid minimum or retained-model list")
        ids={ident(x) for x in retain}
        if len(ids)!=len(retain): raise ValueError("duplicate retained model")
        a={k for k,m in before.items() if not excludes(m,need)}
        b={k for k,m in after.items() if not excludes(m,need)}
        if not ids<=a: raise ValueError("retained models must already support the pinned baseline workload")
        loss=[{"model":k,"reasons":excludes(after[k],need) if k in after else ["model_removed"]} for k in sorted(a-b)]
        flags=[]
        if len(b)<n: flags.append("minimum_unmet")
        if not ids<=b: flags.append("retained_models_missing")
        report.append(dict(workload=j,baseline=sorted(a),candidate=sorted(b),baseline_meets_minimum=len(a)>=n,
                           minimum=n,retained=sorted(ids),lost=loss,gained=sorted(b-a),flags=flags))
    return dict(schema="deepthan0ssnap.registry-guard.v1",ready=not any(row["flags"] for row in report),
                inputs={k:p[k] for k in ("before_sha256","candidate_sha256","workloads_sha256")},policy_sha256=sha(pin),
                added_models=sorted(set(after)-set(before)),removed_models=sorted(set(before)-set(after)),workloads=report)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("baseline","candidate","workloads","policy"): p.add_argument(k,type=Path)
    a=p.parse_args()
    def read(path):
        with path.open("rb") as src: data=src.read(8*2**20+1)
        if len(data)>8*2**20: raise ValueError("input exceeds 8 MiB")
        return data
    try: r=verify(*(read(getattr(a,k)) for k in ("baseline","candidate","workloads","policy")))
    except (OSError,ValueError,TypeError,RecursionError) as e: p.exit(2,"RegistryGuard: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(not r["ready"])

if __name__=="__main__": raise SystemExit(main())
