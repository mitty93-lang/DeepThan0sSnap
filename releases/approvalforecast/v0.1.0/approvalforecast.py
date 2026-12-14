"""Review whether saved approval windows cover the proposed local work period."""
import argparse
from datetime import timedelta
from hashlib import sha256
import json
from pathlib import Path
from rostergate import ledger,timestamp,format_time
def digest(b):return sha256(b).hexdigest()
def shape(x,k):
    if type(x) is not dict or set(x)!=set(k.split()):raise ValueError("expected fields: "+k)
def pairs(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def load(b):return json.loads(b,object_pairs_hook=pairs)
def review(spec,plan,state):
    p=load(spec);shape(p,"plan_sha256 state_sha256 as_of horizon duration_minutes")
    if p["plan_sha256"]!=digest(plan) or p["state_sha256"]!=digest(state):raise ValueError("saved plan or state differs from the reviewed digest")
    a,h=timestamp(p["as_of"]),timestamp(p["horizon"])
    if not a<=h<=a+timedelta(days=30):raise ValueError("horizon must cover up to thirty days")
    pl,st=load(plan),load(state); current=ledger(pl,st,a)
    durations=p["duration_minutes"]
    if type(durations) is not dict or set(durations)!={x["id"] for x in pl["tasks"]}:
        raise ValueError("declare one duration for each task in the pinned plan")
    if any(type(v) is not int or not 1<=v<=1440 for v in durations.values()):raise ValueError("work durations must be 1–1440 minutes")
    auth={(x["task"],x["occurrence"]):x for x in st["approvals"]};out=[];excluded=0
    for row in current["entries"]:
        due=timestamp(row["due"]); name=row["task"]; occurrence=row["occurrence"]
        if due>h:
            excluded+=1;continue
        if row["status"]=="completed":
            out.append(dict(task=name,occurrence=occurrence,status="completed",reasons=[]));continue
        start=max(a,due);end=start+timedelta(minutes=durations[name]);issues=[]
        ap=auth.get((name,occurrence))
        if ap is None:issues.append("approval_absent")
        elif ap["fingerprint"]!=row["fingerprint"]:issues.append("approval_fingerprint_changed")
        else:
            grant=timestamp(ap["granted"]);expiry=timestamp(ap["expires"])
            if grant>start:issues.append("approval_not_granted_at_start")
            if expiry<end:issues.append("approval_expires_before_finish")
        if row["missing_dependencies"]:issues.append("dependencies_not_completed_as_of")
        out.append(dict(task=name,occurrence=occurrence,status="review" if issues else "covered_by_saved_approval",
            reasons=issues,minutes=durations[name],window=[format_time(start),format_time(end)]))
    return dict(schema="deepthan0ssnap.approval-forecast.v1",as_of=format_time(a),horizon=format_time(h),
               saved_plan_sha256=digest(plan),saved_state_sha256=digest(state),review_policy_sha256=digest(spec),
               review_rows=sum(bool(x["reasons"]) for x in out),future_rows_outside_horizon=excluded,occurrences=out)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("policy","plan","state"):p.add_argument(n,type=Path)
    a=p.parse_args()
    def read(path):
        with path.open("rb") as f:b=f.read(2**20+1)
        if len(b)>2**20:raise ValueError("input exceeds 1 MiB")
        return b
    try:r=review(*(read(getattr(a,n)) for n in ("policy","plan","state")))
    except (OSError,ValueError,TypeError,RecursionError,OverflowError) as e:p.exit(2,"ApprovalForecast: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(bool(r["review_rows"]))
if __name__=="__main__":raise SystemExit(main())
