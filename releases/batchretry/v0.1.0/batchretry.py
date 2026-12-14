"""Prepare a locally reviewed retry subset of a saved managed batch result."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from batchjoin import reconcile,records,unique
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\Z")
def digest(b):return hashlib.sha256(b).hexdigest()
def read(root,n,limit):
    if type(n) is not str or not NAME.fullmatch(n):raise ValueError("use a simple local file basename")
    p=root/n
    if p.is_symlink() or not p.is_file():raise ValueError("expected local regular input")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("local input exceeds size limit")
    return b
def inspect(manifest):
    raw=read(manifest.parent,manifest.name,65536); m=json.loads(raw,object_pairs_hook=unique)
    if type(m) is not dict or set(m)!={"input","key","outputs","retry_codes","include_missing","max_retry"}:
        raise ValueError("invalid retry policy")
    outputs,codes,missing,limit=(m[k] for k in ("outputs","retry_codes","include_missing","max_retry"))
    if type(outputs) is not list or not 1<=len(outputs)<=32 or type(codes) is not list or len(codes)>100 or any(type(i) is not int or not 1<=i<=65535 for i in codes) or len(set(codes))!=len(codes) or type(missing) is not bool or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("invalid output list, allowlist or retry count")
    b=read(manifest.parent,m["input"],8*2**20)
    shards=[];total=0;seen=set()
    for o in outputs:
        if type(o) is not dict or set(o)!={"file","kind"} or type(o["file"]) is not str or o["file"] in seen:
            raise ValueError("invalid or duplicate output shard")
        seen.add(o["file"])
        data=read(manifest.parent,o["file"],8*2**20)
        total+=len(data)
        if total>16*2**20:raise ValueError("outputs exceed total data limit")
        shards.append((o["kind"],data))
    joined=reconcile(b,shards,m["key"])
    lines=b.splitlines(); selected=[]
    for e in joined["exceptions"]:
        if e["status"]=="missing" and missing or e["status"]=="failed" and e["error_code"] in codes:
            i=e["input_line"]
            selected.append({"source_line":i,"key_sha256":e["key_sha256"],"reason":e["status"],"line_sha256":digest(lines[i-1])})
    block=[]
    if joined["foreign_keys"]:block.append("foreign_output_keys")
    if joined["counts"].get("duplicate_or_conflicting_output"):block.append("duplicate_or_conflicting_output")
    if len(selected)>limit:block.append("retry_cap_exceeded")
    result={"schema":"deepthan0ssnap.batchretry.v1","policy_sha256":digest(raw),"input_sha256":joined["input_sha256"],"output_shards":joined["output_shards"],"counts":joined["counts"],"eligible_count":len(selected),"review_required":block,"entries":selected}
    return result,lines
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("--approved-plan",type=Path);a=p.parse_args()
    try:
        plan,lines=inspect(a.manifest)
        if a.approved_plan is not None:
            ref=a.approved_plan
            if json.loads(read(ref.parent,ref.name,2**20),object_pairs_hook=unique)!=plan:
                raise ValueError("local data no longer matches the reviewed plan")
            if plan["review_required"]:
                raise ValueError("manual anomalies block the retry export")
            # Copy only eligible original bytes, preserving feature formatting.
            sys.stdout.buffer.write(b"".join(lines[r["source_line"]-1]+b"\n" for r in plan["entries"]))
        else:
            print(json.dumps(plan,indent=2))
        return int(bool(plan["review_required"]))
    except (OSError,ValueError,TypeError,RecursionError):
        print("invalid batch review, blocked export, or mismatched approval",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
