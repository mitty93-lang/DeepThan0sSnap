"""Compare local model-config architecture declarations with scoped SGLang evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
SOURCE=re.compile(r"[a-z][a-z0-9_]{0,63}\.py")
RELEASE=re.compile(r"v[0-9]+\.[0-9]+\.[0-9]+(?:\.post[0-9]+)?")

def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d

def read(raw):
    if len(raw)>1<<20:raise ValueError("input exceeds 1 MiB")
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique)

def names(a):
    if not isinstance(a,list) or not 1<=len(a)<=64 or any(not isinstance(n,str) or not NAME.fullmatch(n) for n in a):
        raise ValueError("expected 1–64 architecture identifiers")
    if len(set(a))!=len(a):raise ValueError("duplicate architecture")
    return a

def evaluate(config_raw,evidence_raw):
    c,e=map(read,(config_raw,evidence_raw))
    if not isinstance(c,dict) or 'architectures' not in c:raise ValueError("missing architectures declaration")
    declared=names(c['architectures'])
    if not isinstance(e,dict) or set(e)!={'release','modules'} or not isinstance(e['release'],str) or not RELEASE.fullmatch(e['release']):
        raise ValueError("invalid SGLang evidence release")
    modules=e['modules']
    if not isinstance(modules,dict) or not 1<=len(modules)<=64:raise ValueError("invalid evidence modules")
    index={}
    for f,classes in modules.items():
        if not SOURCE.fullmatch(f):raise ValueError("invalid module filename")
        for n in names(classes):
            if n in index:raise ValueError("conflicting native evidence entries")
            index[n]=f
    prefix=f"https://github.com/sgl-project/sglang/blob/{e['release']}/python/sglang/srt/models/"
    matches=[dict(architecture=n,native_evidence_url=prefix+index[n] if n in index else None) for n in declared]
    present=[n for n in declared if n in index]
    # Known properties only; do not expose vendor values, references, or model paths.
    extra=dict(auto_map_declared=bool(c.get('auto_map')),quantization_declared=bool(c.get('quantization_config')))
    if not present:decision="no_match_in_supplied_evidence"
    elif len(present)>1:decision="multiple_declarations_match"
    else:decision="native_architecture_evidence_found"
    return dict(schema='deepthan0ssnap.archmatch.v1',decision=decision,sglang_release=e['release'],
                evidence_scope='partial_native_entryclass_metadata_only',architectures=matches,
                model_config_sha256=hashlib.sha256(config_raw).hexdigest(),
                evidence_sha256=hashlib.sha256(evidence_raw).hexdigest(),review_flags=extra)

def file(path):
    with path.open('rb') as f:return f.read((1<<20)+1)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model_config',type=Path);p.add_argument('evidence',type=Path)
    a=p.parse_args()
    try:r=evaluate(file(a.model_config),file(a.evidence))
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Compatibility input rejected: {exc}",file=sys.stderr);return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r['decision']=='no_match_in_supplied_evidence')
if __name__=="__main__":sys.exit(main())
