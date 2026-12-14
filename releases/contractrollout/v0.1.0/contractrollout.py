"""Qualify a local structured-output contract upgrade and rollback."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from contractdiff import compare
from shapegate import contract,read_json,record_result,Invalid
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}\Z")
MAX_ROW=256*1024
def identity(k):return type(k) is str and ID.fullmatch(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(root,n,cap):
    if not identity(n):raise ValueError("expected a local simple filename")
    p=root/n
    if p.is_symlink() or not p.is_file():raise ValueError("expected a regular non-linked input")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError("input exceeds size limit")
    return b
def qualify(path):
    root=path.parent; raw=read(root,path.name,65536)
    m=read_json(raw,65536)
    if type(m) is not dict or set(m)!={"old_schema","new_schema","fixtures","rollback_required"} or type(m["rollback_required"]) is not bool:
        raise ValueError("invalid qualification manifest")
    old=read(root,m["old_schema"],MAX_ROW);new=read(root,m["new_schema"],MAX_ROW);rows=read(root,m["fixtures"],8*1024*1024)
    ov,nv=contract(old),contract(new)
    analysis=compare(read_json(old,MAX_ROW),read_json(new,MAX_ROW))
    tests=rows.splitlines()
    if not 1<=len(tests)<=10000:raise ValueError("expected 1–10000 saved trial fixtures")
    found=[];seen=set();count={"forward_regressions":0,"accepted_new_only":0,"rejected_both":0,"expectation_mismatches":0}
    supported_new=0;supported_old=0
    for i,test in enumerate(tests,1):
        f=read_json(test,MAX_ROW)
        if type(f) is not dict or set(f)!={"id","arguments","expected_old","expected_new"} or not identity(f["id"]) or f["id"] in seen or any(type(f[k]) is not bool for k in ("expected_old","expected_new")):
            raise ValueError("invalid or duplicate fixture")
        seen.add(f["id"])
        b=json.dumps(f["arguments"],ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        a,z=(record_result(b,v,i) for v in (ov,nv))
        expect=a["valid"]==f["expected_old"] and z["valid"]==f["expected_new"]
        supported_old+=a["valid"];supported_new+=z["valid"]
        count["forward_regressions"]+=a["valid"] and not z["valid"]
        count["accepted_new_only"]+=z["valid"] and not a["valid"]
        count["rejected_both"]+=not z["valid"] and not a["valid"]
        count["expectation_mismatches"]+=not expect
        found.append({"id":f["id"],"argument_sha256":sha(b),"old_valid":a["valid"],"new_valid":z["valid"],"expectation_match":expect,"old_rules":a.get("issues",[]),"new_rules":z.get("issues",[])})
    reasons=[]
    if not analysis["accepts_all_old_arguments"]:reasons.append("schema_breaks_upgrade")
    if m["rollback_required"] and not analysis["accepts_all_new_arguments"]:reasons.append("schema_breaks_rollback")
    if count["forward_regressions"]:reasons.append("observed_forward_regression")
    if m["rollback_required"] and count["accepted_new_only"]:reasons.append("observed_rollback_regression")
    if count["expectation_mismatches"]:reasons.append("fixture_expectation_mismatch")
    if not supported_old or not supported_new:reasons.append("missing_accepted_coverage")
    return {"schema":"deepthan0ssnap.contractrollout.v1","ready":not reasons,"reasons":reasons,"rollback_required":m["rollback_required"],"sha256":{"manifest":sha(raw),"old_schema":sha(old),"new_schema":sha(new),"fixtures":sha(rows)},"static":analysis,"counts":count,"fixtures":found}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);a=p.parse_args()
    try:o=qualify(a.manifest);print(json.dumps(o,indent=2,ensure_ascii=True));return int(not o["ready"])
    except (ValueError,OSError,Invalid,TypeError,RecursionError):
        print("invalid or unsupported local contract workflow",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
