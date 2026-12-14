"""Review pinned SGLang architecture evidence for a saved group of model configs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from archmatch import evaluate,unique,NAME

def load(b):return json.loads(b,object_pairs_hook=unique)
def digest(b):return hashlib.sha256(b).hexdigest()
def shape(d,k):
    if type(d) is not dict or set(d)!=set(k.split()):raise ValueError("expected keys: "+k)
def tag(s):
    if type(s) is not str or not re.fullmatch(r"[a-z][a-z0-9-]{0,63}",s):raise ValueError("invalid saved config label")
    return s
def pin(s,b):
    if type(s) is not str or not re.fullmatch("[a-f0-9]{64}",s) or s!=digest(b):
        raise ValueError("input SHA-256 mismatch")
def compare(spec,before,after,configs):
    d=load(spec);shape(d,"baseline_sha256 candidate_sha256 models")
    pin(d["baseline_sha256"],before);pin(d["candidate_sha256"],after)
    models=d["models"]
    if type(models) is not dict or not 1<=len(models)<=32 or set(models)!=set(configs):raise ValueError("config labels must match all declared models")
    rows=[]; releases=None
    for k,p in sorted(models.items()):
        tag(k);shape(p,"sha256 required_architecture permit_review_flags")
        pin(p["sha256"],configs[k])
        required=p["required_architecture"]
        if type(required) is not str or not NAME.fullmatch(required) or type(p["permit_review_flags"]) is not bool:
            raise ValueError("invalid required architecture or manual review policy")
        a,b=evaluate(configs[k],before),evaluate(configs[k],after)
        releases=[a["sglang_release"],b["sglang_release"]]
        aa={e["architecture"]:bool(e["native_evidence_url"]) for e in a["architectures"]}
        bb={e["architecture"]:bool(e["native_evidence_url"]) for e in b["architectures"]}
        if required not in aa:raise ValueError("required class must be explicitly named in the saved config")
        notes=[]
        if not bb[required]:notes.append("required_architecture_missing_from_candidate_evidence")
        if not p["permit_review_flags"] and any(b["review_flags"].values()):notes.append("special_configuration_requires_review")
        rows.append(dict(id=k,required=required,declared=sorted(aa),previously_supported=aa[required],
            candidate_supports=bb[required],previous_evidence=sorted(n for n,v in aa.items() if v),
            candidate_evidence=sorted(n for n,v in bb.items() if v),lost=sorted(n for n in aa if aa[n] and not bb[n]),
            gained=sorted(n for n in aa if bb[n] and not aa[n]),review_flags=b["review_flags"],
            holds=notes))
    return dict(schema="deepthan0ssnap.arch-roll.v1",ready=not any(x["holds"] for x in rows),models=rows,
                plan_sha256=digest(spec),evidence=[dict(version=r,sha256=digest(b)) for r,b in zip(releases,[before,after])])
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("policy","baseline","candidate"):p.add_argument(k,type=Path)
    p.add_argument("--config",action="append",required=True)
    a=p.parse_args()
    def read(path):
        with Path(path).open("rb") as f:b=f.read(2**20+1)
        if len(b)>2**20:raise ValueError("input exceeds 1 MiB")
        return b
    try:
        config={}
        if len(a.config)>32:raise ValueError("too many configs")
        for x in a.config:
            n,sep,f=x.partition("=");tag(n)
            if not sep or not f or n in config:raise ValueError("duplicate or malformed config input")
            config[n]=read(f)
        r=compare(read(a.policy),read(a.baseline),read(a.candidate),config)
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"ArchRoll: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return int(not r["ready"])
if __name__=="__main__":raise SystemExit(main())
