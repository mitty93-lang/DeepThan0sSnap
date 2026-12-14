"""Choose a declared reasoning preset from matched, already-scored runs."""
import argparse,hashlib,json,re,sys
from fractions import Fraction as F
from pathlib import Path
IDENT=re.compile(r"[A-Za-z0-9_.:-]{1,100}\Z")
def reqint(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError("invalid integer measure")
    return v
def keyed(s):
    return type(s) is str and IDENT.fullmatch(s)
def decide(raw):
    x=json.loads(raw)
    if type(x) is not dict or set(x)!={"minimum_pass_basis_points","maximum_p95_ms","maximum_mean_output_tokens","profiles","measures"}:
        raise ValueError("unexpected evaluation fields")
    quality=reqint(x["minimum_pass_basis_points"],0,10000)
    max_p95=reqint(x["maximum_p95_ms"],1,10**9)
    max_mean=reqint(x["maximum_mean_output_tokens"],1,10**9)
    names=x["profiles"]; obs=x["measures"]
    if type(names) is not list or not 2<=len(names)<=12 or any(not keyed(p) for p in names) or len(set(names))!=len(names) or type(obs) is not list or not 2<=len(obs)<=20000:
        raise ValueError("invalid profiles or observations")
    groups={p:{} for p in names}
    for row in obs:
        if type(row) is not dict or set(row)!={"profile","case","latency_ms","output_tokens","passed"}:
            raise ValueError("invalid observation fields")
        p,k=row["profile"],row["case"]
        if not keyed(p) or p not in groups or not keyed(k) or k in groups[p] or type(row["passed"]) is not bool:
            raise ValueError("duplicate case or unrecognized profile")
        groups[p][k]=(reqint(row["latency_ms"],1,10**9),reqint(row["output_tokens"],0,10**9),row["passed"])
    cases=set(groups[names[0]])
    if not cases or any(set(rows)!=cases for rows in groups.values()):
        raise ValueError("every profile needs the same cases")
    n=len(cases); result=[]; elig=[]
    for p,rows in sorted(groups.items()):
        a=list(rows.values())
        p95=sorted(r[0] for r in a)[(95*n+99)//100-1]
        mean=F(sum(r[1] for r in a),n)
        passed=sum(r[2] for r in a)
        probs=[]
        if passed*10000<quality*n:probs.append("below_quality_threshold")
        if p95>max_p95:probs.append("above_latency_threshold")
        if mean>max_mean:probs.append("above_mean_output_threshold")
        result.append({"profile":p,"cases":n,"passed":passed,"p95_ms":p95,"mean_output_tokens_exact":str(mean),"reasons":probs})
        if not probs:elig.append((mean,p95,-passed,p))
    return {"input_sha256":hashlib.sha256(raw).hexdigest(),"recommended_profile":min(elig)[3] if elig else None,"profiles":result}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("measurements",type=Path);a=p.parse_args()
    try:
        with a.measurements.open("rb") as f:raw=f.read(2**20+1)
        if len(raw)>2**20:raise ValueError("input too large")
        r=decide(raw);print(json.dumps(r,indent=2));return int(r["recommended_profile"] is None)
    except (ValueError,TypeError,OSError,RecursionError):
        print("invalid paired measurements",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
