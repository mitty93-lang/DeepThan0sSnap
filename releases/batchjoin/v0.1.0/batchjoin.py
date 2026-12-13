"""Reconcile Vertex AI keyed JSONL batch exports with local input rows."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

MAX_FILE=8<<20
MAX_ROWS=20000
def digest(b):
    return hashlib.sha256(b).hexdigest()
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d
def constant(s):
    raise ValueError("nonfinite JSON number")
def key(x):
    if not (type(x) is int and abs(x)<=2**53-1 or isinstance(x,str) and 1<=len(x)<=128 and not any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in x)):
        raise ValueError("keys must be bounded integers or short strings")
    return digest(json.dumps(x,ensure_ascii=True,separators=(',',':')).encode('ascii'))
def records(p):
    if len(p)>MAX_FILE:raise ValueError("shard exceeds 8 MiB")
    for i,line in enumerate(p.splitlines(),1):
        if i>MAX_ROWS:raise ValueError("shard exceeds row limit")
        if not line.strip():raise ValueError("blank JSONL line")
        if len(line)>256<<10:raise ValueError("JSONL row exceeds 256 KiB")
        obj=json.loads(line.decode('utf-8'),object_pairs_hook=unique,parse_constant=constant)
        if not isinstance(obj,dict):raise ValueError("each row must be a JSON object")
        yield obj

def reconcile(input_raw,shards,key_field):
    if not isinstance(key_field,str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}",key_field):raise ValueError("invalid input key field")
    expected={}
    for i,record in enumerate(records(input_raw),1):
        k=key(record.get(key_field))
        if k in expected:raise ValueError("repeated input key")
        expected[k]=i
    if not expected or not 1<=len(shards)<=32:raise ValueError("require nonempty inputs and 1–32 output shards")
    observed={}
    digests=[]
    total=0
    for kind,raw in shards:
        digests.append(dict(kind=kind,sha256=digest(raw)))
        if kind not in {'prediction','failure'}:raise ValueError("unknown shard type")
        for r in records(raw):
            total+=1
            if total>MAX_ROWS:raise ValueError("total output rows exceed 20,000")
            k=key(r.get('key'))
            if kind=='prediction' and 'error' in r:raise ValueError("error row in prediction shard")
            if kind=='failure':
                err=r.get('error')
                if not isinstance(err,dict) or type(err.get('code')) is not int or err['code']<=0:
                    raise ValueError("failure row lacks nonzero integer error code")
                code=err['code']
            else:code=None
            observed.setdefault(k,[]).append((kind,code))
    counts=Counter()
    exceptions=[]
    for k,i in expected.items():
        sightings=observed.get(k,[])
        if not sightings:status='missing'
        elif len(sightings)>1:status='duplicate_or_conflicting_output'
        elif sightings[0][0]=='failure':status='failed'
        else:status='predicted'
        counts[status]+=1
        if status!='predicted':
            e=dict(input_line=i,key_sha256=k,status=status)
            if status=='failed':e['error_code']=sightings[0][1]
            exceptions.append(e)
    foreign=[dict(key_sha256=k,records=len(v)) for k,v in sorted(observed.items()) if k not in expected]
    return dict(schema='deepthan0ssnap.batchjoin.v1',input_sha256=digest(input_raw),output_shards=digests,
                expected=len(expected),output_rows=total,counts=dict(sorted(counts.items())),exceptions=exceptions,foreign_keys=foreign)

def load(p):
    with p.open('rb') as f:return f.read(MAX_FILE+1)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path);p.add_argument('--key',required=True)
    p.add_argument('--predictions',action='append',type=Path,default=[])
    p.add_argument('--failures',action='append',type=Path,default=[]);a=p.parse_args()
    try:
        if not 1<=len(a.predictions)+len(a.failures)<=32:raise ValueError("expected one to 32 output shards")
        r=reconcile(load(a.input),[(kind,load(path)) for kind,paths in [('prediction',a.predictions),('failure',a.failures)] for path in paths],a.key)
    except (OSError,ValueError,RecursionError) as e:
        print(f"Batch files rejected: {e}",file=sys.stderr);return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(bool(r['exceptions'] or r['foreign_keys']))
if __name__=='__main__':sys.exit(main())
