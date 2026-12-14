"""Review queue and run limits from one independently pinned saved job export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from jobtrace import report,instant,elapsed,unique,DONE
def digest(b):return sha256(b).hexdigest()
def bounds(x):
    if type(x) is not int or not 1<=x<=10**10:raise ValueError("limits must be 1–10^10 milliseconds")
    return x*1000
def review(raw,plan):
    p=json.loads(plan,object_pairs_hook=unique)
    if type(p) is not dict or set(p)!={"capture_sha256","as_of","max_queue_ms","max_run_ms"}:
        raise ValueError("invalid review plan")
    if p["capture_sha256"]!=digest(raw):raise ValueError("capture digest does not match review plan")
    t=instant(p["as_of"]); qlim,rlim=bounds(p["max_queue_ms"]),bounds(p["max_run_ms"])
    base=report(raw)
    if not base["jobs"]:raise ValueError("empty export cannot establish a job budget result")
    rows={digest(row["id"].encode("ascii")):row for row in json.loads(raw,object_pairs_hook=unique)}
    def view(value,lim,kind):
        return dict(microseconds=value,kind=kind,
                    state="insufficient_evidence" if value is None else "over_limit" if value>lim else "within_limit")
    out=[]
    for r in base["jobs"]:
        j=rows[r["job_key"]];stage=r["stage"]
        events=[instant(j[k]) if j.get(k) is not None else None for k in ("created_at","started_at","finished_at")]
        created,started,ended=events
        if any(e>t for e in events if e is not None):raise ValueError("capture stores an event after the approved observation time")
        q,runtime=r["queue_microseconds"],r["run_microseconds"]
        if r["flags"]:
            qq=view(None,qlim,"unknown");rv=view(None,rlim,"unknown")
        elif stage=="SCHEDULING" and started is None:
            qq=view(elapsed(created,t),qlim,"observed_elapsed");rv=view(None,rlim,"not_started");rv["state"]="not_applicable"
        elif stage=="RUNNING":
            qq=view(q,qlim,"measured");rv=view(elapsed(started,t),rlim,"observed_elapsed")
        elif stage in DONE and started is None:
            # No start recorded on a terminal row is not evidence of zero run time.
            qq=view(None,qlim,"unknown");rv=view(None,rlim,"unknown")
        else:
            qq=view(q,qlim,"measured" if q is not None else "unknown")
            rv=view(runtime,rlim,"measured" if runtime is not None else "unknown")
        holds=bool(r["flags"]) or any(x["state"] in ("over_limit","insufficient_evidence") for x in (qq,rv))
        out.append(dict(job_key=r["job_key"],stage=stage,queue=qq,run=rv,record_flags=r["flags"],review_needed=holds))
    return dict(schema="deepthan0ssnap.job-budget.v1",as_of=t.isoformat(),capture_sha256=digest(raw),policy_sha256=digest(plan),
                queue_limit_us=qlim,run_limit_us=rlim,review_jobs=sum(x["review_needed"] for x in out),jobs=out)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("capture",type=Path);p.add_argument("plan",type=Path);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:b=f.read(8*2**20+1)
        if len(b)>8*2**20:raise ValueError("input exceeds 8 MiB")
        return b
    try:r=review(read(a.capture),read(a.plan))
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"JobBudget: "+str(e)+"\n")
    print(json.dumps(r,sort_keys=True,indent=2));return int(bool(r["review_jobs"]))
if __name__=="__main__":raise SystemExit(main())
