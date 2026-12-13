"""Check local capacity arithmetic for a SageMaker JumpStart blue/green plan."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

REGION=re.compile(r"[a-z]{2}-(?:[a-z]+-){1,3}[1-9][0-9]?")
TYPE=re.compile(r"ml\.[a-z0-9]+\.[a-z0-9]+")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
VERSION=re.compile(r"[0-9]+(?:\.[0-9]+){1,3}")
def keys(x,k):
    if not isinstance(x,dict) or set(x)!=set(k.split()):raise ValueError("unexpected fields")
def count(n):
    if type(n) is not int or not 0<=n<=1000000:raise ValueError("counts must be integers between zero and one million")
    return n
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def fleet(layout):
    if not isinstance(layout,dict) or len(layout)>128:raise ValueError("expected up to 128 instance types")
    for k,n in layout.items():
        if not TYPE.fullmatch(k):raise ValueError("invalid instance type")
        count(n)
    return layout
def plan(d):
    keys(d,"region model_id model_version blue green other quotas")
    for field,pattern in [('region',REGION),('model_id',NAME),('model_version',VERSION)]:
        val=d[field]
        if not isinstance(val,str) or not pattern.fullmatch(val):raise ValueError(f"invalid {field}")
    blue,green,other,quota=(fleet(d[k]) for k in ('blue','green','other','quotas'))
    if not sum(blue.values()) or not sum(green.values()):raise ValueError("the blue and green fleets each need at least one instance")
    rows=[]
    for typ in sorted(blue.keys()|green.keys()|other.keys()|quota.keys()):
        o,b,g=other.get(typ,0),blue.get(typ,0),green.get(typ,0)
        pre,peak,post=o+b,o+b+g,o+g
        limit=quota.get(typ)
        margin=None if limit is None else limit-peak
        finding='no_quota_input' if margin is None else 'over_limit' if margin<0 else 'within_limit'
        if peak:
            rows.append(dict(instance_type=typ,before=pre,overlap=peak,after=post,declared_limit=limit,
                             margin_at_overlap=margin,finding=finding))
    return dict(schema="deepthan0ssnap.fleetmargin.v1",region=d['region'],model_id=d['model_id'],
                model_version=d['model_version'],decision="needs_review" if any(x['finding']!='within_limit' for x in rows) else "within_declared_overlap_limits",counts=rows)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("scenario",type=Path);a=p.parse_args()
    try:
        with a.scenario.open('rb') as f:raw=f.read((1<<20)+1)
        if len(raw)>1<<20:raise ValueError("input exceeds 1 MiB")
        r=plan(json.loads(raw.decode('utf-8'),object_pairs_hook=unique));r['input_sha256']=hashlib.sha256(raw).hexdigest()
    except (ValueError,OSError,RecursionError) as e:
        print(f"Cannot check fleet capacity: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True,indent=2))
    return int(r['decision']=='needs_review')
if __name__=='__main__':sys.exit(main())
