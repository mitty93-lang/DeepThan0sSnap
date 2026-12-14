"""Compare offline model prompt-encoding captures without exposing content."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

HEX=re.compile(r"[0-9a-f]{64}\Z")
IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:@-]{0,191}\Z")
FIELDS={"model","revision","tokenizer_sha256","prompt_sha256",
        "prompt_tokens","reserved_output_tokens","context_tokens","fits","excess_tokens"}


def number(x):
    return type(x) is int and 0<=x<=2**32-1


def hexdigest(x):
    return isinstance(x,str) and HEX.fullmatch(x) is not None


def unique(rows):
    result={}
    for k,v in rows:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def record(raw):
    if len(raw)>2**21:
        raise ValueError("record exceeds 2 MiB")
    d=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if not isinstance(d,dict) or not FIELDS<=d.keys():
        raise ValueError("expected complete RecipeCheck summary")
    if any(not isinstance(d[k],str) or not IDENT.fullmatch(d[k]) for k in ("model","revision")):
        raise ValueError("invalid model or revision")
    if not all(hexdigest(d[k]) for k in ("tokenizer_sha256","prompt_sha256")):
        raise ValueError("invalid digest")
    if any(not number(d[k]) for k in ("prompt_tokens","reserved_output_tokens","context_tokens","excess_tokens")) or not d["context_tokens"] or type(d["fits"]) is not bool:
        raise ValueError("invalid token budget")
    used=d["prompt_tokens"]+d["reserved_output_tokens"]
    if d["excess_tokens"]!=max(0,used-d["context_tokens"]) or d["fits"]!=(used<=d["context_tokens"]):
        raise ValueError("contradictory budget fields")
    msg=d.get("prompt")
    if "prompt" in d:
        if not isinstance(msg,str) or hashlib.sha256(msg.encode()).hexdigest()!=d["prompt_sha256"]:
            raise ValueError("prompt bytes do not match declared SHA-256")
    tokens=d.get("token_ids")
    if "token_ids" in d:
        if not isinstance(tokens,list) or len(tokens)>100000 or len(tokens)!=d["prompt_tokens"] or not all(map(number,tokens)):
            raise ValueError("token ID vector and count disagree")
    return d


def sealing(values):
    h=hashlib.sha256()
    for v in values:
        h.update(struct.pack(">I",v))
    return h.hexdigest()


def changed(a,b):
    p=0
    for x,y in zip(a,b):
        if x!=y: break
        p+=1
    q=0
    while q<min(len(a),len(b))-p and a[len(a)-1-q]==b[len(b)-1-q]:
        q+=1
    return {"shared_prefix_tokens":p,"shared_suffix_tokens":q,
            "before_range":[p,len(a)-q],"after_range":[p,len(b)-q],
            "before_changed_sha256":sealing(a[p:len(a)-q]),"after_changed_sha256":sealing(b[p:len(b)-q])}


def compare(left,right):
    a,b=record(left),record(right)
    flags=[]
    if (a["model"],a["revision"])!=(b["model"],b["revision"]):
        flags.append("model_revision_changed")
    same_tok=a["tokenizer_sha256"]==b["tokenizer_sha256"]
    if not same_tok:
        flags.append("tokenizer_digest_changed")
    same_prompt=a["prompt_sha256"]==b["prompt_sha256"]
    if not same_prompt:
        flags.append("prompt_digest_changed")
    if not all("prompt" in x for x in (a,b)):
        flags.append("prompt_bytes_not_supplied")
    budget_keys=("context_tokens","reserved_output_tokens")
    if any(a[k]!=b[k] for k in budget_keys):
        flags.append("configured_budget_changed")
    if not a["fits"] or not b["fits"]:
        flags.append("at_least_one_capture_over_budget")
    x,y=a.get("token_ids"),b.get("token_ids")
    region=None
    if x is None or y is None:
        flags.append("token_ids_not_supplied")
    elif same_tok and x!=y:
        flags.append("token_ids_changed")
        region=changed(x,y)
    return {"pass":not flags,"findings":flags,
            "before":{k:a[k] for k in (*budget_keys,"prompt_tokens","fits","excess_tokens")},
            "after":{k:b[k] for k in (*budget_keys,"prompt_tokens","fits","excess_tokens")},
            "comparable_token_ids":same_tok and x is not None and y is not None,
            "changed_region":region}


def load(path):
    with path.open("rb") as f:
        return f.read(2**21+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path);p.add_argument("after",type=Path)
    a=p.parse_args()
    try:
        r=compare(load(a.before),load(a.after))
        print(json.dumps(r,indent=2,sort_keys=True))
        return int(not r["pass"])
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"capture error: {e}\n")


if __name__=="__main__":
    raise SystemExit(main())
