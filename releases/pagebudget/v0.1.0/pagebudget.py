"""Plan dense single-device vLLM key/value cache pages offline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

MODEL="layers kv_heads head_size head_size_v dtype block_size context_limit cache_bytes"
WIDTHS={"float16":2,"bfloat16":2,"float32":4}
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")

def fields(doc,keys):
    if not isinstance(doc,dict) or set(doc)!=set(keys.split()):raise ValueError("unexpected object keys")
def integer(v,lo,hi):
    if type(v) is not int or not lo<=v<=hi:raise ValueError(f"integer outside [{lo}, {hi}]")
    return v
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d

def plan(doc):
    fields(doc,"layout requests")
    d,r=doc["layout"],doc["requests"]
    fields(d,MODEL)
    if not isinstance(d["dtype"],str) or d["dtype"] not in WIDTHS:raise ValueError("unsupported dense dtype")
    width=WIDTHS[d["dtype"]]
    layers=integer(d["layers"],1,512)
    heads=integer(d["kv_heads"],1,1024)
    dims=integer(d["head_size"],1,8192)+integer(d["head_size_v"],1,8192)
    block=integer(d["block_size"],1,1024)
    max_len=integer(d["context_limit"],1,1048576)
    budget=integer(d["cache_bytes"],0,2**60)
    page=layers*heads*dims*width*block
    capacity,slack=divmod(budget,page)
    if not isinstance(r,list) or not 1<=len(r)<=10000:raise ValueError("expected 1–10,000 requests")
    rows=[]
    ids=set()
    pages=0
    for x in r:
        fields(x,"id prompt_tokens output_tokens")
        i=x["id"]
        if not isinstance(i,str) or not ID.fullmatch(i) or i in ids:raise ValueError("invalid or duplicate request ID")
        ids.add(i)
        n=integer(x["prompt_tokens"],1,1048576)+integer(x["output_tokens"],0,1048576)
        count=(n+block-1)//block
        outcome="admitted"
        if n>max_len:outcome="context_limit_exceeded"
        elif pages+count>capacity:outcome="cache_budget_exceeded"
        else:pages+=count
        rows.append(dict(id=i,tokens=n,pages=count,tail_tokens=count*block-n,allocated_bytes=count*page if outcome=="admitted" else 0,outcome=outcome))
    return dict(schema="deepthan0ssnap.pagebudget.v1",scope="dense_full_attention_single_device_payload_only",
                bytes_per_block_all_layers=page,capacity_blocks=capacity,slack_bytes=slack,admitted_blocks=pages,
                admitted_bytes=pages*page,remaining_blocks=capacity-pages,requests=rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",type=Path)
    args=p.parse_args()
    try:
        with args.scenario.open("rb") as f: raw=f.read((2<<20)+1)
        if len(raw)>2<<20:raise ValueError("input exceeds 2 MiB")
        report=plan(json.loads(raw.decode("utf-8"),object_pairs_hook=unique))
        report["input_sha256"]=hashlib.sha256(raw).hexdigest()
    except (ValueError,OSError,RecursionError) as e:
        print(f"Scenario rejected: {e}",file=sys.stderr);return 2
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(any(r["outcome"]!="admitted" for r in report["requests"]))

if __name__=="__main__":
    sys.exit(main())
