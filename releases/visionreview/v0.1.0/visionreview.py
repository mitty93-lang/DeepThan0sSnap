"""Verify comparable saved visual-answer batches using a pinned review plan."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
HEX=re.compile(r"[0-9a-f]{64}")
def h(b):return hashlib.sha256(b).hexdigest()
def shape(x,k):
    if type(x) is not dict or set(x)!=set(k.split()):raise ValueError("expected fields: "+k)
def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def decode(b):return json.loads(b,object_pairs_hook=pairs)
def valid(x,rule):return type(x) is str and rule.fullmatch(x) is not None
def norm(t):
    if type(t) is not str or not t or len(t)>10000:raise ValueError("answer outside supported bounds")
    s=" ".join(unicodedata.normalize("NFC",t).casefold().split())
    if not s:raise ValueError("empty normalized answer")
    return s
def capture(b,declared):
    found={}
    lines=b.splitlines()
    if len(lines)>2500:raise ValueError("capture contains too many lines")
    for row in lines:
        d=decode(row)
        if type(d) is not dict or not valid(d.get("id"),ID):raise ValueError("invalid capture row ID")
        k=d["id"]
        if k in found or k not in declared:raise ValueError("duplicate or undeclared capture ID")
        if not valid(d.get("model_revision"),ID) or not valid(d.get("runtime"),ID):
            raise ValueError("capture must name the recorded model and runtime revisions")
        v=d.get("status")
        if v not in ("complete","truncated","error"):raise ValueError("unknown capture status")
        if d.get("image_sha256")!=declared[k]["image_sha256"]:raise ValueError("image identity differs from reviewed plan")
        found[k]=d
    return found
def review(policy,old,new):
    p=decode(policy);shape(p,"baseline_sha256 candidate_sha256 cases")
    if p["baseline_sha256"]!=h(old) or p["candidate_sha256"]!=h(new):raise ValueError("capture digest mismatch")
    cases=p["cases"]
    if type(cases) is not dict or not 1<=len(cases)<=2500:raise ValueError("need 1–2500 reviewed cases")
    for i,e in cases.items():
        shape(e,"image_sha256 acceptable_answers")
        a=e["acceptable_answers"]
        if not valid(i,ID) or not valid(e["image_sha256"],HEX) or type(a) is not list or not 1<=len(a)<=25:
            raise ValueError("invalid case rule")
        e["acceptable_answers"]={norm(x) for x in a}
        if len(e["acceptable_answers"])!=len(a):raise ValueError("duplicate normalized answer variant")
    first,second=capture(old,cases),capture(new,cases)
    def status(d,e):
        if d is None:return "missing"
        if d["status"]!="complete":return d["status"]
        return "match" if norm(d.get("answer")) in e["acceptable_answers"] else "different"
    out=[]
    for k,e in sorted(cases.items()):
        a,b=status(first.get(k),e),status(second.get(k),e)
        out.append(dict(id=k,baseline=a,candidate=b,regression=a=="match" and b!="match",
                        improvement=b=="match" and a!="match",
                        baseline_model=first[k]["model_revision"] if k in first else None,
                        candidate_model=second[k]["model_revision"] if k in second else None))
    return dict(schema="deepthan0ssnap.vision-review.v1",policy_sha256=h(policy),cases=out,
                match_counts={k:sum(x[k]=="match" for x in out) for k in ("baseline","candidate")},
                regressions=sum(x["regression"] for x in out),ready=all(x["candidate"]=="match" for x in out))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("policy","baseline","candidate"):p.add_argument(k,type=Path)
    a=p.parse_args()
    def read(path):
        with path.open("rb") as f:b=f.read(8*2**20+1)
        if len(b)>8*2**20:raise ValueError("input exceeds 8 MiB")
        return b
    try:r=review(*(read(getattr(a,k)) for k in ("policy","baseline","candidate")))
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"VisionReview: "+str(e)+"\n")
    print(json.dumps(r,sort_keys=True,indent=2));return int(not r["ready"])
if __name__=="__main__":raise SystemExit(main())
