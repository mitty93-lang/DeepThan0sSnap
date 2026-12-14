"""Track changed eligibility review findings for one exact saved manifest."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from usagefence import verify,read,exact,HEX,tag
def h(b):return sha256(b).hexdigest()
def differential(policy,before,after,manifest):
    p=read(policy);exact(p,"before_sha256 current_sha256 manifest_sha256")
    if not tag(p["manifest_sha256"],HEX) or p["manifest_sha256"]!=h(manifest):raise ValueError("candidate manifest digest does not match")
    old=verify(before,manifest,p["before_sha256"])
    new=verify(after,manifest,p["current_sha256"])
    a,b=({r["candidate_row"]:set(r["codes"]) for r in x["findings"]} for x in (old,new))
    categories=("newly_held","still_held","finding_cleared","unchanged_clear")
    counts={k:{c:0 for c in categories} for k in old["split_counts"]}
    changes=[]
    for i,r in enumerate(read(manifest)["records"],1):
        x,y=a.get(i,set()),b.get(i,set())
        cat="still_held" if x and y else "newly_held" if y else "finding_cleared" if x else "unchanged_clear"
        k=r["split"];counts[k][cat]+=1
        if x or y:changes.append(dict(row=i,split=k,category=cat,reasons_added=sorted(y-x),reasons_cleared=sorted(x-y),
                                      current_reasons=sorted(y)))
    return dict(schema="deepthan0ssnap.usage-delta.v1",ready_under_current_snapshot=not b,policy_sha256=h(policy),
                input_sha256=p,current_held_rows=len(b),previous_held_rows=len(a),split_summary=counts,review=changes)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("review_plan","previous","current","manifest"):p.add_argument(k,type=Path)
    a=p.parse_args()
    def read_b(path):
        with path.open("rb") as f:b=f.read(8*2**20+1)
        if len(b)>8*2**20:raise ValueError("input exceeds 8 MiB")
        return b
    try:r=differential(*(read_b(getattr(a,k)) for k in ("review_plan","previous","current","manifest")))
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"UsageDelta: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["ready_under_current_snapshot"])
if __name__=="__main__":raise SystemExit(main())
