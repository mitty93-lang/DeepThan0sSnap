"""Compile an offline OpenRouter provider preference draft from declared capabilities."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

SLUG=re.compile(r'[a-z0-9][a-z0-9_-]{0,63}(?:/[a-z0-9][a-z0-9_.-]{0,95})?')
PARAM=re.compile(r'[a-z][a-z0-9_]{0,63}')
def require_keys(d,s):
    if not isinstance(d,dict) or set(d)!=set(s.split()):raise ValueError("unexpected object keys")
def array(d,ref,n):
    if not isinstance(d,list) or len(d)>n or any(not isinstance(i,str) or not ref.fullmatch(i) for i in d) or len(set(d))!=len(d):
        raise ValueError("invalid or duplicate list entries")
    return d
def unique(fields):
    out={}
    for k,v in fields:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def plan(d):
    require_keys(d,"model candidates policy")
    require_keys(d["policy"],"priority blocked parameters prohibit_fallback")
    m,p,c=d["model"],d["policy"],d["candidates"]
    if not isinstance(m,str) or not SLUG.fullmatch(m) or '/' not in m:raise ValueError("expected exact model ID")
    pref=array(p["priority"],SLUG,64);block=set(array(p["blocked"],SLUG,64))
    wanted=set(array(p["parameters"],PARAM,64))
    if not pref or type(p["prohibit_fallback"]) is not bool:raise ValueError("priority and explicit fallback policy required")
    if not isinstance(c,list) or len(c)>128:raise ValueError("expected up to 128 candidate rows")
    index={}
    for row in c:
        require_keys(row,"provider supports")
        sid=row["provider"]
        if not isinstance(sid,str) or not SLUG.fullmatch(sid) or sid in index:raise ValueError("invalid or duplicate provider")
        index[sid]=set(array(row["supports"],PARAM,128))
    result=[];eligible=[]
    for sid in pref:
        if sid in block:status="excluded"
        elif sid not in index:status="no_snapshot_row"
        else:
            missing=sorted(wanted-index[sid])
            if missing:
                result.append(dict(provider=sid,status="missing_parameters",missing=missing));continue
            status="eligible"
            eligible.append(sid)
        result.append(dict(provider=sid,status=status))
    request={"provider":{"only":eligible,"order":eligible,"require_parameters":True,
                           "allow_fallbacks":not p["prohibit_fallback"]}} if eligible else None
    return dict(schema="deepthan0ssnap.routeproof.v1",model=m,mode="draft_from_declared_snapshot",
                candidates=result,request_fragment=request)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("scenario",type=Path);a=p.parse_args()
    try:
        with a.scenario.open('rb') as f: raw=f.read((1<<20)+1)
        if len(raw)>1<<20:raise ValueError("input exceeds 1 MiB")
        r=plan(json.loads(raw.decode('utf-8'),object_pairs_hook=unique))
        r['input_sha256']=hashlib.sha256(raw).hexdigest()
    except (ValueError,OSError,RecursionError) as e:
        print(f"Cannot compile route draft: {e}",file=sys.stderr);return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["request_fragment"] is None)
if __name__=='__main__':sys.exit(main())
