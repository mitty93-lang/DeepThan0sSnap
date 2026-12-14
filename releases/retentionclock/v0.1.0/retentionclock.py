"""Evaluate declared date-only retention windows without touching records."""
import argparse,json
from datetime import date,timedelta
from pathlib import Path

def day(x):
    if not isinstance(x,str): raise ValueError("date required")
    d=date.fromisoformat(x)
    if d.isoformat()!=x: raise ValueError("use YYYY-MM-DD")
    return d

def evaluate(d):
    if type(d) is not dict or set(d)!={"as_of","records"} or type(d["records"]) is not list or len(d["records"])>5000:
        raise ValueError("expected as_of and up to 5000 records")
    now=day(d["as_of"])
    report=[];seen=set()
    for r in d["records"]:
        if type(r) is not dict or set(r)!={"id","completed","retention_days","hold"}:
            raise ValueError("invalid record fields")
        i=r["id"];n=r["retention_days"];h=r["hold"]
        if not isinstance(i,str) or not i or len(i)>100 or any(not (c.isalnum() or c in "-_") for c in i) or i in seen:
            raise ValueError("invalid or duplicate ID")
        if type(n) is not int or not 0<=n<=36500 or type(h) is not bool: raise ValueError("invalid duration or hold")
        seen.add(i)
        a=day(r["completed"])
        if a>now: raise ValueError("completion is in the future")
        end=a+timedelta(days=n)
        report.append({"id":i,"review_on":end.isoformat(),"state":"hold" if h else "review_due" if now>=end else "not_due"})
    return {"as_of":now.isoformat(),"records":report}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("records",type=Path);a=p.parse_args()
    try:
        with a.records.open("rb") as f: b=f.read(1048577)
        if len(b)>1048576:raise ValueError("input exceeds 1 MiB")
        print(json.dumps(evaluate(json.loads(b.decode())),indent=2))
    except (OSError,ValueError,OverflowError,RecursionError) as e:p.exit(2,f"input error: {e}\n")
if __name__=="__main__":main()
