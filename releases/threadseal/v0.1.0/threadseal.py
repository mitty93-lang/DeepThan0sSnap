"""Export only explicitly selected, separately approved offline reading copies."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from threadpocket import rows,create,strict
def h(b):return sha256(b).hexdigest()
def shape(d,k):
    if type(d) is not dict or set(d)!=set(k.split()):raise ValueError("expected fields: "+k)
def load(b):return json.loads(b,object_pairs_hook=strict)
def preview(raw,plan):
    p=load(plan);shape(p,"input_sha256 include title format")
    if p["input_sha256"]!=h(raw):raise ValueError("source transcript not the approved byte version")
    inc=p["include"];f=p["format"];r=rows(raw)
    if type(inc) is not list or not 1<=len(inc)<=len(r) or f not in ("html","text"):raise ValueError("invalid selection or format")
    if any(type(n) is not int or not 1<=n<=len(r) for n in inc) or len(set(inc))!=len(inc):raise ValueError("invalid or repeated exchange index")
    keep=set(inc);omit=[str(i) for i,_,_ in r if i not in keep]
    page=create(raw,p["title"],f,omit).encode("utf-8")
    return dict(schema="deepthan0ssnap.thread-seal.v1",transcript_sha256=h(raw),plan_sha256=h(plan),output_sha256=h(page),
                format=f,output_bytes=len(page),included=sorted(keep),omitted=len(omit)),page
def authorize(r,approval):
    p=load(approval);shape(p,"transcript_sha256 plan_sha256 output_sha256")
    if any(p[i]!=r[i] for i in p):raise ValueError("approval must match source, plan and exact output")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("transcript",type=Path);p.add_argument("plan",type=Path)
    p.add_argument("--approval",type=Path);p.add_argument("--output",type=Path);a=p.parse_args()
    def read(path,cap):
        with path.open("rb") as f:d=f.read(cap+1)
        if len(d)>cap:raise ValueError("input exceeds limit")
        return d
    try:
        if (a.approval is None)!=(a.output is None):raise ValueError("approval and output must be provided together")
        r,page=preview(read(a.transcript,2*2**20),read(a.plan,65536))
        if a.approval is not None:
            authorize(r,read(a.approval,65536))
            if a.output.suffix!=(".html" if r["format"]=="html" else ".txt"):raise ValueError("filename suffix doesn't match approved format")
            with a.output.open("xb") as o:o.write(page)
        r["output_written"]=a.output is not None
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,"ThreadSeal: "+str(e)+"\n")
    print(json.dumps(r,indent=2,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
