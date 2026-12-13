"""Build a verifiable human review sheet from local claim and evidence files."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re
import sys
from bisect import bisect_right

TOKEN=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}")
DIGEST=re.compile(r"[0-9a-f]{64}")
LIMIT=1<<20

def unique(items):
    obj={}
    for k,v in items:
        if k in obj: raise ValueError("duplicate JSON key")
        obj[k]=v
    return obj

def read(path):
    with path.open("rb") as f: raw=f.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError("file exceeds 1 MiB")
    return raw.decode("utf-8"),hashlib.sha256(raw).hexdigest()

def token(x):
    return isinstance(x,str) and TOKEN.fullmatch(x) and x not in {".",".."}

def string(s,maximum,empty=False):
    return isinstance(s,str) and (empty or bool(s.strip())) and len(s)<=maximum and not any(0xD800<=ord(c)<=0xDFFF or (ord(c)<32 and c not in '\r\n\t') for c in s)

def shape(row,req,opt=()):
    if not isinstance(row,dict) or not set(req)<=row.keys() or not row.keys()<=set(req)|set(opt):
        raise ValueError("unexpected object fields")

def select(source, selector):
    exact,prefix,suffix=(selector.get(k,"") for k in ("exact","prefix","suffix"))
    pos=source.find(exact)
    found=None
    examined=0
    while pos!=-1:
        examined+=1
        if examined>10000: return "too_many_candidates",None
        end=pos+len(exact)
        if source[max(0,pos-len(prefix)):pos]==prefix and source[end:end+len(suffix)]==suffix:
            if found is not None: return "ambiguous",None
            found=(pos,end)
        pos=source.find(exact,pos+1)
    return ("located",found) if found is not None else ("quote_not_found",None)

def analyze(doc,root):
    shape(doc,["sources","claims"])
    sources=doc["sources"]
    claims=doc["claims"]
    if not isinstance(sources,dict) or not 1<=len(sources)<=16 or not isinstance(claims,list) or not 1<=len(claims)<=100:
        raise ValueError("require 1–16 sources and 1–100 claims")
    source_index={}
    for sid,src in sorted(sources.items()):
        shape(src,["title","sha256"])
        if not token(sid) or not string(src["title"],160) or not isinstance(src["sha256"],str) or not DIGEST.fullmatch(src["sha256"]):
            raise ValueError("invalid source declaration")
        file=root/(sid+".txt")
        if file.is_symlink() or not file.is_file():
            source_index[sid]=(None,[],None,"source_missing"); continue
        text,actual=read(file)
        if actual!=src["sha256"]:
            source_index[sid]=(None,[],actual,"source_changed"); continue
        text=text.replace("\r\n","\n").replace("\r","\n")
        linebreaks=[m.start() for m in re.finditer("\n",text)]
        source_index[sid]=(text,linebreaks,actual,None)
    ids=set()
    outputs=[]
    counts={}
    for claim in claims:
        shape(claim,["id","claim","citations"])
        cid=claim["id"]
        citations=claim["citations"]
        if not token(cid) or cid in ids or not string(claim["claim"],2000) or not isinstance(citations,list) or len(citations)>8:
            raise ValueError("invalid or duplicate claim")
        ids.add(cid)
        checks=[]
        for check in citations:
            shape(check,["source","exact"],["prefix","suffix"])
            sid=check["source"]
            if not token(sid) or sid not in sources or not string(check["exact"],500) or any(not string(check.get(k,""),180,True) for k in ("prefix","suffix")):
                raise ValueError("invalid quote selector or undeclared source")
            source,lines,digest,status=source_index[sid]
            span=None
            if status is None: status,span=select(source,check)
            out=dict(source=sid,title=sources[sid]["title"],status=status,source_sha256=digest,quote=check["exact"])
            if span is not None:
                a,b=span
                out.update(start_char=a,end_char=b,start_line=1+bisect_right(lines,a-1),end_line=1+bisect_right(lines,b-2))
            checks.append(out)
        result="ready_for_human_review" if checks and all(c["status"]=="located" for c in checks) else "evidence_gap"
        counts[result]=counts.get(result,0)+1
        outputs.append(dict(id=cid,claim=claim["claim"],status=result,citations=checks))
    return dict(schema="deepthan0ssnap.drafttrace.v1",summary=counts,claims=outputs)

def html(report):
    h=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>DraftTrace review</title><h1>DraftTrace evidence review</h1><p>Located text is ready for human relevance review.</p>']
    for c in report["claims"]:
        h.append(f'<section><h2>{escape(c["id"])}: {escape(c["status"].replace("_"," "))}</h2><p>{escape(c["claim"])}</p><ul>')
        if not c["citations"]: h.append('<li>No citations provided</li>')
        for a in c["citations"]:
            loc=f' · lines {a["start_line"]}–{a["end_line"]}' if "start_line" in a else ""
            h.append(f'<li>{escape(a["title"])} · {a["status"].replace("_"," ")}{loc}<blockquote><pre>{escape(a["quote"])}</pre></blockquote></li>')
        h.append('</ul></section>')
    return '\n'.join(h)+'\n</html>\n'

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("claims",type=Path)
    p.add_argument("source_dir",type=Path)
    p.add_argument("--format",choices=("json","html"),default="json")
    p.add_argument("--require-all",action="store_true")
    a=p.parse_args()
    try:
        text,_=read(a.claims)
        r=analyze(json.loads(text,object_pairs_hook=unique),a.source_dir)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid review input: {exc}",file=sys.stderr);return 2
    print(html(r) if a.format=="html" else json.dumps(r,indent=2,ensure_ascii=True),end="" if a.format=="html" else "\n")
    return 1 if a.require_all and r["summary"].get("evidence_gap") else 0

if __name__=="__main__":
    sys.exit(main())
