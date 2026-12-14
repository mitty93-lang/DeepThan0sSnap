"""Gate saved client streaming captures against exact text baselines and each other."""
import argparse, hashlib, json, re, sys
from pathlib import Path
from streamreceipt import audit as audit_openai
from messagespool import audit as audit_messages
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\Z")
DIGEST=re.compile(r"[0-9a-f]{64}\Z")
LIMIT=2*1024*1024
def read(p,n):
    with p.open("rb") as f:b=f.read(n+1)
    if len(b)>n:raise ValueError("file exceeds input limit")
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
def no_dups(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate manifest key")
        d[k]=v
    return d
def adapter(b,dialect):
    if dialect=="messages":
        x=audit_messages(b,True)
        return "complete",x["events_seen"],[r["text"] for r in x["blocks"]]
    x=audit_openai(b,dialect)
    return ("complete" if x["status"]=="completed" else x["status"]),x["frames"],[r["text"] for r in x["output"]]
def execute(manifest):
    raw=read(manifest,65536); spec=json.loads(raw,object_pairs_hook=no_dups)
    if type(spec) is not dict or set(spec)!={"cases","compare"}:
        raise ValueError("expected cases and compare")
    cases,groups=spec["cases"],spec["compare"]
    if type(cases) is not list or not 1<=len(cases)<=40 or type(groups) is not list or len(groups)>40:
        raise ValueError("invalid fixture or comparison count")
    outcomes={};captured=0
    for item in cases:
        if type(item) is not dict or set(item)!={"id","file","dialect","expected_text_sha256"}:
            raise ValueError("invalid case record")
        ident,name,dialect,want=(item[k] for k in ("id","file","dialect","expected_text_sha256"))
        if any(type(i) is not str or not KEY.fullmatch(i) for i in (ident,name)) or ident in outcomes or dialect not in ("chat","responses","messages") or type(want) is not str or not DIGEST.fullmatch(want):
            raise ValueError("invalid case ID, path, dialect or text digest")
        p=manifest.parent/name
        if p.is_symlink() or not p.is_file():raise ValueError("capture is not a local regular file")
        b=read(p,LIMIT);captured+=len(b)
        if captured>16*1024*1024:raise ValueError("batch exceeds 16 MiB")
        result={"id":ident,"dialect":dialect,"capture_sha256":sha(b)}
        try:state,events,parts=adapter(b,dialect)
        except (ValueError,TypeError,KeyError,RecursionError,AttributeError):
            result.update(status="invalid_capture", text_sha256=None)
        else:
            text="".join(parts).encode()
            digest=sha(text)
            result.update(status=("match" if digest==want else "text_mismatch") if state=="complete" else "incomplete_capture",text_sha256=digest,bytes=len(text),parts=len(parts),events=events)
        outcomes[ident]=result
    comparisons=[]; used=set()
    for g in groups:
        if type(g) is not list or len(g)!=2 or any(type(k) is not str or k not in outcomes for k in g) or g[0]==g[1]:
            raise ValueError("invalid comparison case IDs")
        key=tuple(sorted(g))
        if key in used:raise ValueError("duplicate comparison")
        used.add(key); a,c=(outcomes[k] for k in g)
        if any(s["status"] not in {"match","text_mismatch"} for s in (a,c)):
            delta="capture_unavailable"
        else:
            delta="same_text" if a["text_sha256"]==c["text_sha256"] else "different_text"
        comparisons.append({"cases":g,"result":delta})
    ok=all(r["status"]=="match" for r in outcomes.values()) and all(g["result"]=="same_text" for g in comparisons)
    return {"manifest_sha256":sha(raw),"passed":ok,"cases":list(outcomes.values()),"comparisons":comparisons}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);a=p.parse_args()
    try:
        x=execute(a.manifest);print(json.dumps(x,indent=2));return int(not x["passed"])
    except (OSError,ValueError,TypeError,RecursionError):
        print("invalid fixture manifest or local input",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
