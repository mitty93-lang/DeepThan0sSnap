"""Check saved primary and fallback approval records on a handoff timeline."""
import argparse
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import re
from region_clasp import evaluate,day

LABEL=re.compile(r"[a-z][a-z0-9-]{0,63}")
HEX=re.compile(r"[a-f0-9]{64}")
def shape(x,k):
    if type(x) is not dict or set(x)!=set(k.split()):raise ValueError("expected fields: "+k)
def label(x):
    if type(x) is not str or not LABEL.fullmatch(x):raise ValueError("invalid route or phase label")
    return x
def unique(xs):
    d={}
    for k,v in xs:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def decode(b):return json.loads(b,object_pairs_hook=unique)
def digest(b):return hashlib.sha256(b).hexdigest()

def check(plan,captures):
    d=decode(plan);shape(d,"start end route_pins phases")
    first,last=day(d["start"]),day(d["end"])
    if not first<=last or (last-first).days>365:raise ValueError("handoff horizon must be at most 366 days")
    pins=d["route_pins"]
    if type(pins) is not dict or not 1<=len(pins)<=24 or set(pins)!=set(captures):
        raise ValueError("capture labels must match route pins")
    routes={}
    for route,pin in sorted(pins.items()):
        label(route)
        if type(pin) is not str or not HEX.fullmatch(pin) or digest(captures[route])!=pin:
            raise ValueError("route bundle digest mismatch")
        bundle=decode(captures[route]);shape(bundle,"deployment policy terms_json")
        saved=bundle["terms_json"]
        if type(saved) is not str:raise ValueError("expected exact terms as a JSON string")
        blob=saved.encode("utf-8")
        routes[route]=(bundle["deployment"],decode(blob),digest(blob),bundle["policy"])
    phases=d["phases"]
    if type(phases) is not list or not 1<=len(phases)<=40:raise ValueError("provide 1–40 phases")
    cursor=first; output=[]; names=set(); used=set()
    for p in phases:
        shape(p,"id from through primary alternatives min_alternatives")
        i,primary=label(p["id"]),label(p["primary"])
        a,b=day(p["from"]),day(p["through"])
        if i in names or a!=cursor or not a<=b<=last:raise ValueError("phases must cover the horizon contiguously in order")
        names.add(i);cursor=b+timedelta(days=1)
        alt=p["alternatives"]; minimum=p["min_alternatives"]
        if type(alt) is not list or len(alt)>23 or type(minimum) is not int or not 0<=minimum<=len(alt):
            raise ValueError("invalid fallback minimum")
        refs=[primary]+[label(x) for x in alt]
        if len(set(refs))!=len(refs) or any(x not in routes for x in refs):raise ValueError("duplicate or unknown route in phase")
        actual=[tuple(routes[x][0].get(k) for k in ("provider","product","deployment","endpoint","selected_region")) for x in refs if type(routes[x][0]) is dict]
        if any(actual.count(x)>1 for x in actual):raise ValueError("route aliases cannot count as separate fallbacks")
        used.update(refs); checks={}
        for n in refs:
            cases=[evaluate(*routes[n],q) for q in sorted({a,b})]
            checks[n]=dict(approved_all_days=all(x["allowed"] for x in cases),
                           endpoint_day_checks=[{"day":x["as_of"],"reason_codes":x["reasons"]} for x in cases])
        allowed_alt=sum(checks[x]["approved_all_days"] for x in alt)
        output.append(dict(id=i,starts=a.isoformat(),through=b.isoformat(),primary=primary,minimum_alternatives=minimum,
            approved_alternatives=allowed_alt,routes=checks,passed=checks[primary]["approved_all_days"] and allowed_alt>=minimum))
    if cursor!=last+timedelta(days=1) or used!=set(pins):raise ValueError("incomplete phase coverage or unused pinned route")
    return dict(schema="deepthan0ssnap.region-handoff.v1",plan_sha256=digest(plan),pinned_routes=pins,
                ready=all(s["passed"] for s in output),phases=output)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("--route",action="append",required=True);a=p.parse_args()
    def read(path):
        with Path(path).open("rb") as f:b=f.read(262145)
        if len(b)>262144:raise ValueError("plan or route exceeds 256 KiB")
        return b
    try:
        data={}
        if len(a.route)>24:raise ValueError("too many route files")
        for r in a.route:
            n,s,f=r.partition("=");label(n)
            if not s or not f or n in data:raise ValueError("invalid or duplicate route input")
            data[n]=read(f)
        result=check(read(a.plan),data)
    except (OSError,TypeError,ValueError,RecursionError,OverflowError,AttributeError) as e:p.exit(2,"RegionHandoff: "+str(e)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True));return int(not result["ready"])
if __name__=="__main__":raise SystemExit(main())
