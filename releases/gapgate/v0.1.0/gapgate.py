"""Audit saved fill-in-the-middle results and release reviewed candidate bytes locally."""
import argparse,ast,hashlib,json,re,sys
from pathlib import Path
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
def ident(k):return type(k) is str and KEY.fullmatch(k)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(p):
    o={}
    for k,v in p:
        if k in o:raise ValueError("duplicate JSON field")
        o[k]=v
    return o
def read(root,n,cap):
    if not ident(n):raise ValueError("use a portable local basename")
    p=root/n
    if p.is_symlink() or not p.is_file():raise ValueError("no regular local input")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError("input exceeds limit")
    return b
def txt(v,maxlen):
    if type(v) is not str or not v or "<|" in v or any(ord(c)<32 and c not in "\r\t\n" for c in v):
        raise ValueError("invalid capture text or control marker")
    b=v.encode("utf-8")
    if len(b)>maxlen:raise ValueError("text exceeds byte limit")
    return b
def inspect(path):
    root=path.parent;raw=read(root,path.name,65536); d=json.loads(raw,object_pairs_hook=unique)
    if type(d) is not dict or set(d)!={"cases","expected_model_sha256","max_insert_bytes"} or type(d["cases"]) is not list or not 1<=len(d["cases"])<=100 or type(d["max_insert_bytes"]) is not int or not 1<=d["max_insert_bytes"]<=8192 or type(d["expected_model_sha256"]) is not str or not HEX.fullmatch(d["expected_model_sha256"]):
        raise ValueError("invalid callback review manifest")
    outputs={}; rows=[]; seen=set()
    for item in d["cases"]:
        if type(item) is not dict or set(item)!={"id","request","result"} or not ident(item["id"]) or item["id"] in seen:
            raise ValueError("duplicate or invalid case")
        tag=item["id"];seen.add(tag)
        req=read(root,item["request"],32768); rep=read(root,item["result"],65536)
        a=json.loads(req,object_pairs_hook=unique); b=json.loads(rep,object_pairs_hook=unique)
        if type(a) is not dict or set(a)!={"prefix","suffix","format"} or a["format"] not in ("text","python") or type(b) is not dict:
            raise ValueError("unrecognized request or result shape")
        pre=txt(a["prefix"],4096); post=txt(a["suffix"],4096)
        if len(pre)+len(post)>4096:raise ValueError("captured context exceeds 4096 bytes")
        problems=[]; ins=None; candidate=None
        try:ins=txt(b.get("middle"),d["max_insert_bytes"])
        except ValueError:problems.append("insert_missing_invalid_or_too_large")
        if b.get("model_sha256")!=d["expected_model_sha256"]:problems.append("model_pin_mismatch")
        if b.get("format")!=a["format"]:problems.append("declared_format_mismatch")
        if b.get("prefix_sha256")!=sha(pre) or b.get("suffix_sha256")!=sha(post):problems.append("original_context_digest_mismatch")
        if ins is not None:
            candidate=pre+ins+post
            if b.get("candidate_sha256")!=sha(candidate):problems.append("candidate_digest_mismatch")
            if a["format"]=="python":
                try:ast.parse(candidate.decode("utf-8"))
                except (SyntaxError,ValueError):problems.append("invalid_python_syntax")
        if not problems:outputs[tag]=candidate
        rows.append({"id":tag,"format":a["format"],"request_sha256":sha(req),"result_sha256":sha(rep),"candidate_sha256":sha(candidate) if candidate is not None else None,"accepted":not problems,"issues":problems})
    return {"schema":"deepthan0ssnap.gapgate.v1","manifest_sha256":sha(raw),"accepted_count":len(outputs),"cases":rows},outputs
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("--approved-receipt",type=Path);p.add_argument("--emit-id");a=p.parse_args()
    try:
        if bool(a.emit_id)!=bool(a.approved_receipt):raise ValueError("candidate export requires reviewed receipt and ID")
        r,payload=inspect(a.manifest)
        if a.emit_id:
            p=a.approved_receipt
            approval=json.loads(read(p.parent,p.name,2**20),object_pairs_hook=unique)
            if approval!=r or a.emit_id not in payload:raise ValueError("approval changed or selected case was not accepted")
            sys.stdout.buffer.write(payload[a.emit_id]);return 0
        print(json.dumps(r,indent=2));return int(r["accepted_count"]!=len(r["cases"]))
    except (OSError,ValueError,TypeError,RecursionError):
        print("invalid capture, changed approval, or unapproved candidate",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
