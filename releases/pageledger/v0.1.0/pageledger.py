"""Compare two saved document extraction exports against an approved unit-change plan."""
import argparse,hashlib,json,re,sys
from pathlib import Path
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,120}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
KINDS={"page","document","slide","worksheet"}
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    o={}
    for k,v in pairs:
        if k in o:raise ValueError("duplicate JSON field")
        o[k]=v
    return o
def parsed(b):return json.loads(b,object_pairs_hook=unique)
def read(root,n,cap):
    if type(n) is not str or not NAME.fullmatch(n):raise ValueError("use simple regular local filenames")
    path=root/n
    if path.is_symlink() or not path.is_file():raise ValueError("missing regular extraction file")
    with path.open("rb") as f:j=f.read(cap+1)
    if len(j)>cap:raise ValueError("input exceeds limit")
    return j
def key(n,k,p):
    if type(n) is not str or not NAME.fullmatch(n) or type(k) is not str or k not in KINDS or type(p) is not int or not 1<=p<=100:
        raise ValueError("invalid document-unit identity")
    return n,k,p
def capture(b):
    units={}; docs={}; lines=b.splitlines()
    if not 1<=len(lines)<=2000:raise ValueError("expected 1–2000 document unit rows")
    for row in lines:
        q=parsed(row)
        if type(q) is not dict or q.get("schema_version")!=1 or q.get("catalogue_id")!="DS-CAP-05-03" or type(q.get("document")) is not dict:
            raise ValueError("invalid DocParse export")
        d=q["document"];t=key(d.get("name"),q.get("unit_kind"),q.get("number"))
        if t in units or type(q.get("text")) is not str or type(q.get("method")) is not str or not NAME.fullmatch(q["method"]) or type(d.get("sha256")) is not str or not HEX.fullmatch(d["sha256"]):
            raise ValueError("invalid or repeated unit record")
        if (q.get("status"),bool(q["text"])) not in (("text",True),("no_text",False)):
            raise ValueError("inconsistent extracted text status")
        if docs.setdefault(t[0],d["sha256"])!=d["sha256"]:
            raise ValueError("same basename represents different source files")
        text=q["text"].encode()
        units[t]={"text_sha256":sha(text),"text_bytes":len(text),"method":q["method"],"status":q["status"]}
    return units,docs
def execute(p):
    raw=read(p.parent,p.name,65536);m=parsed(raw)
    if type(m) is not dict or set(m)!={"before","after","approved_before_sha256","expected_changes"} or type(m["expected_changes"]) is not list or len(m["expected_changes"])>2000:
        raise ValueError("invalid release review manifest")
    b=read(p.parent,m["before"],8*2**20);a=read(p.parent,m["after"],8*2**20)
    if sha(b)!=m["approved_before_sha256"]:raise ValueError("prior approved import digest mismatch")
    old,old_docs=capture(b);new,new_docs=capture(a); expected={}
    for e in m["expected_changes"]:
        if type(e) is not dict or set(e)!={"document","kind","number","change"} or e["change"] not in ("added","removed","changed"):
            raise ValueError("invalid approved unit change")
        k=key(e["document"],e["kind"],e["number"])
        if k in expected:raise ValueError("duplicate expected change")
        expected[k]=e["change"]
    rows=[];issues=0
    for k in sorted(old.keys()|new.keys()|expected.keys()):
        b1,a1=old.get(k),new.get(k)
        state="added" if not b1 and a1 else "removed" if b1 and not a1 else "changed" if b1!=a1 else "unchanged"
        matches=expected.get(k,"unchanged")==state
        issues+=not matches
        rows.append({"document":k[0],"kind":k[1],"number":k[2],"change":state,"matches_plan":matches,"before":b1,"after":a1})
    return {"schema":"deepthan0ssnap.pageledger.v1","ready":issues==0,"unapproved_or_missing_changes":issues,"manifest_sha256":sha(raw),"approved_before_sha256":m["approved_before_sha256"],"after_sha256":sha(a),"changed_source_documents":[k for k in sorted(old_docs.keys()|new_docs.keys()) if old_docs.get(k)!=new_docs.get(k)],"units":rows}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);a=p.parse_args()
    try:
        x=execute(a.manifest);print(json.dumps(x,indent=2));return int(not x["ready"])
    except (OSError,ValueError,TypeError,RecursionError):
        print("invalid saved extraction export or approval",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
