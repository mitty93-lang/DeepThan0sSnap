"""Find a minimum-size model portfolio for declared workloads."""
import argparse
import json
from pathlib import Path
import re

MODALITIES={"text","image","audio","video","embedding"}
CAPS={"generate","stream","structured_output","embed","tool_calling"}
TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}\Z")


def ident(v):
    if not isinstance(v,str) or not TOKEN.fullmatch(v):
        raise ValueError("invalid ID or protocol")
    return v


def listed(v,allowed,empty=False):
    if not isinstance(v,list) or (not v and not empty) or any(not isinstance(i,str) or i not in allowed for i in v) or len(v)!=len(set(v)):
        raise ValueError("invalid or repeated capability or modality")
    return set(v)


def integer(v,minimum):
    if type(v)!=int or not minimum<=v<=10_000_000:
        raise ValueError(f"limits must be integers between {minimum} and 10000000")
    return v


def parse_models(raw):
    if type(raw) is not dict:
        raise ValueError("expected ModelLedger registry or exported list")
    if type(raw.get("version")) is int and raw["version"]==1 and "data" not in raw:
        rows=raw.get("models")
    elif raw.get("object")=="list" and "models" not in raw:
        rows=raw.get("data")
    else:
        raise ValueError("expected ModelLedger schema version 1 or list")
    if not isinstance(rows,list) or len(rows)>2000:
        raise ValueError("expected up to 2000 model declarations")
    result={}
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("model row must be an object")
        i=ident(row.get("id"))
        if i in result:
            raise ValueError(f"duplicate model {i}")
        inp=listed(row.get("input_modalities"),MODALITIES)
        out=listed(row.get("output_modalities"),MODALITIES)
        p=row.get("protocols")
        if not isinstance(p,dict) or not p or len(p)>32:
            raise ValueError("invalid model protocols")
        proto={ident(k):listed(v,CAPS) for k,v in p.items()}
        context=integer(row["context_window"],1) if "context_window" in row else None
        output=integer(row["max_output_tokens"],1) if "max_output_tokens" in row else None
        if context is not None and output is not None and output>context:
            raise ValueError("model output limit exceeds combined context")
        result[i]=(inp,out,proto,context,output)
    return result


def parse_jobs(raw):
    fields={"id","input_modalities","output_modalities","protocol","capabilities","input_tokens","output_tokens"}
    if not isinstance(raw,dict) or set(raw)!={"workloads"} or not isinstance(raw["workloads"],list) or not 1<=len(raw["workloads"])<=10:
        raise ValueError("supply 1 to 10 workloads")
    result={}
    for row in raw["workloads"]:
        if not isinstance(row,dict) or set(row)!=fields:
            raise ValueError("workload has missing or unsupported fields")
        i=ident(row["id"])
        if i in result:
            raise ValueError(f"duplicate workload {i}")
        result[i]=(listed(row["input_modalities"],MODALITIES),listed(row["output_modalities"],MODALITIES),
                    ident(row["protocol"]),listed(row["capabilities"],CAPS,empty=True),
                    integer(row["input_tokens"],0),integer(row["output_tokens"],0))
    return result


def excludes(model,job):
    mi,mo,mp,mc,mt=model
    ji,jo,jp,jc,ji_tokens,jo_tokens=job
    r=[]
    if ji-mi:
        r.append("input_modality")
    if jo-mo:
        r.append("output_modality")
    if jp not in mp:
        r.append("missing_protocol")
    elif jc-mp[jp]:
        r.append("capability")
    if ji_tokens+jo_tokens:
        if mc is None:
            r.append("unknown_context_limit")
        elif mc<ji_tokens+jo_tokens:
            r.append("context_limit")
    if jo_tokens:
        if mt is None:
            r.append("unknown_output_limit")
        elif mt<jo_tokens:
            r.append("output_limit")
    return r


def minimum_masks(masks):
    # Identical coverage masks are interchangeable; keep their lowest ID.
    bymask={}
    goal=0
    for model, mask in sorted(masks.items()):
        if mask:
            bymask.setdefault(mask,model)
            goal|=mask
    state={0:()}
    for mask,model in sorted(bymask.items(),key=lambda r:r[1]):
        for before,team in list(state.items()):
            after=before|mask
            trial=team+(model,)
            current=state.get(after)
            if current is None or (len(trial),trial)<(len(current),current):
                state[after]=trial
    return state[goal]


def cover(registry,workloads):
    models=parse_models(registry)
    jobs=parse_jobs(workloads)
    masks={i:0 for i in models}
    job_rows=[]
    for n,(j,job) in enumerate(sorted(jobs.items())):
        eligible=[]
        excluded={}
        for i,model in sorted(models.items()):
            err=excludes(model,job)
            if err:
                for code in err:
                    excluded[code]=excluded.get(code,0)+1
            else:
                eligible.append(i)
                masks[i]|=1<<n
        job_rows.append({"id":j,"eligible_models":eligible,"exclusion_counts":excluded})
    portfolio=minimum_masks(masks)
    missing=[]
    for row in job_rows:
        row["assigned_model"]=next((p for p in portfolio if p in row["eligible_models"]),None)
        if row["assigned_model"] is None:
            missing.append(row["id"])
    return {"all_workloads_covered":not missing,"missing_workloads":missing,
            "minimum_models_for_coverable_workloads":len(portfolio),"selected_models":portfolio,"workloads":job_rows}


def parse(path):
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:
                raise ValueError(f"duplicate JSON key: {k}")
            r[k]=v
        return r
    with path.open("rb") as f:
        source=f.read(2097153)
    if len(source)>2097152:
        raise ValueError("file exceeds 2 MiB")
    return json.loads(source.decode("utf-8"),object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("registry",type=Path)
    p.add_argument("workloads",type=Path)
    a=p.parse_args()
    try:
        result=cover(parse(a.registry),parse(a.workloads))
    except (ValueError,OSError,RecursionError) as e:
        p.exit(2,f"input error: {e}\n")
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(not result["all_workloads_covered"])


if __name__=="__main__":
    raise SystemExit(main())
