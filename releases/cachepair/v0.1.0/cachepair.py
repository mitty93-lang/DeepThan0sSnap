"""Compare aligned recorded cache usage without inference or a pricing table."""
import argparse
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:@-]{0,127}\Z")
KEYS={"id","route","model","revision","status","usage"}
FIELDS=("prompt_tokens","prompt_cache_hit_tokens","prompt_cache_miss_tokens")
CAP=8*1024*1024


def ident(x):
    return isinstance(x,str) and bool(ID.fullmatch(x))


def object_pairs(items):
    r={}
    for k,v in items:
        if k in r:
            raise ValueError("duplicate JSON key")
        r[k]=v
    return r


def parse(raw):
    if len(raw)>CAP:
        raise ValueError("capture exceeds 8 MiB")
    out={}
    for no,line in enumerate(raw.decode("utf-8").splitlines(),1):
        if not line.strip() or no>50000 or len(line)>2048:
            raise ValueError(f"line {no}: unsupported length or blank line")
        try:
            r=json.loads(line,object_pairs_hook=object_pairs)
        except ValueError as e:
            raise ValueError(f"line {no}: invalid JSON or repeated key") from e
        if not isinstance(r,dict) or set(r)!=KEYS or any(not ident(r[k]) for k in ("id","route","model","revision")):
            raise ValueError(f"line {no}: invalid captured identity")
        if r["id"] in out:
            raise ValueError(f"line {no}: repeated request ID")
        if r["status"] not in ("complete","failed"):
            raise ValueError(f"line {no}: unsupported status")
        u=r["usage"]
        if u is not None:
            if not isinstance(u,dict) or set(u)!=set(FIELDS) or any(type(u[k])!=int or not 0<=u[k]<=10**9 for k in FIELDS):
                raise ValueError(f"line {no}: invalid token counters")
        out[r["id"]]=r
    if not out:
        raise ValueError("empty capture")
    return out


def rate(hit,prompt):
    return str(Fraction(hit,prompt)) if prompt else None


def compare(b,a):
    before,after=parse(b),parse(a)
    group=defaultdict(lambda:[0,0,0,0])
    findings=[]
    for i in sorted(before.keys()|after.keys()):
        if i not in before or i not in after:
            findings.append({"id":i,"reason":"missing_before" if i not in before else "missing_after"})
            continue
        x,y=before[i],after[i]
        row=lambda r:tuple(r[k] for k in ("route","model","revision"))
        if row(x)!=row(y):
            findings.append({"id":i,"reason":"route_model_or_revision_changed"})
            continue
        if x["status"]!="complete" or y["status"]!="complete":
            findings.append({"id":i,"reason":"incomplete_request"})
            continue
        u,v=x["usage"],y["usage"]
        if u is None or v is None:
            findings.append({"id":i,"reason":"missing_cache_counters"})
            continue
        p,h,m=(u[k] for k in FIELDS)
        pp,hh,mm=(v[k] for k in FIELDS)
        if p!=h+m or pp!=hh+mm:
            findings.append({"id":i,"reason":"counters_do_not_add_up"})
            continue
        if p!=pp:
            findings.append({"id":i,"reason":"prompt_token_count_changed"})
            continue
        g=group[row(x)]
        for k,q in enumerate((1,p,h,hh)):
            g[k]+=q
    rows=[]
    for (route,model,revision),(n,p,x,y) in sorted(group.items()):
        rows.append({"route":route,"model":model,"revision":revision,"paired_requests":n,
                     "paired_prompt_tokens":p,"before_cache_hit_tokens":x,"after_cache_hit_tokens":y,
                     "before_hit_rate":rate(x,p),"after_hit_rate":rate(y,p),
                     "cached_token_change":y-x,"uncached_token_change":x-y,
                     "hit_rate_change":rate(y-x,p)})
    return {"before_sha256":hashlib.sha256(b).hexdigest(),"after_sha256":hashlib.sha256(a).hexdigest(),
            "all_requests_aligned":not findings,"groups":rows,"exclusions":findings}


def load(path):
    with path.open("rb") as f:
        return f.read(CAP+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path)
    p.add_argument("after",type=Path)
    d=p.parse_args()
    try:
        report=compare(load(d.before),load(d.after))
        print(json.dumps(report,indent=2,sort_keys=True))
        return int(not report["all_requests_aligned"])
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"capture error: {e}\n")


if __name__=="__main__":
    raise SystemExit(main())
