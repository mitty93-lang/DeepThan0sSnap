"""Search explicitly listed local ThreadHarbor-format conversation exports."""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import sys
import unicodedata


def terms(value):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",value).casefold()))


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read_json(path,limit):
    with path.open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("input exceeds byte limit")
    return json.loads(raw,object_pairs_hook=unique),len(raw)


def search(manifest,root,query,role,include_text):
    tokens=terms(query)
    if len(query)>250 or not 1<=len(tokens)<=20:
        raise ValueError("query must contain 1–20 search terms")
    catalog=manifest["threads"]
    if not isinstance(catalog,list) or not 1<=len(catalog)<=50:
        raise ValueError("provide 1–50 threads")
    seen={}
    used=set()
    results=[]
    total=0
    for entry in catalog:
        k=entry["id"]
        name=entry["file"]
        if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",k) or k in seen:
            raise ValueError("invalid or duplicate thread ID")
        if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,59}\.json",name) or name in used:
            raise ValueError("require distinct local JSON basenames")
        p=root/name
        if p.is_symlink() or not p.is_file():
            raise ValueError("thread is not an approved regular file")
        messages,n=read_json(p,min(2_000_000,10_000_000-total))
        total+=n
        if not isinstance(messages,list) or len(messages)%2 or not 2<=len(messages)<=2000:
            raise ValueError("expect complete user/assistant exchange pairs")
        omit=entry.get("omit_exchanges",[])
        if not isinstance(omit,list) or any(type(x) is not int or not 1<=x<=len(messages)//2 for x in omit) or len(set(omit))!=len(omit):
            raise ValueError("invalid omitted exchange list")
        omitted=set(omit)
        seen[k]=True
        used.add(name)
        for idx,msg in enumerate(messages):
            who="user" if idx%2==0 else "assistant"
            content=msg["content"]
            if msg["role"]!=who or not isinstance(content,str) or len(content)>50000:
                raise ValueError("invalid message role, content or count")
            exchange=idx//2+1
            if exchange in omitted or role!="any" and role!=who or not tokens<=terms(content):
                continue
            row=dict(thread=k,exchange=exchange,role=who)
            if include_text: row["text"]=content
            results.append(row)
            if len(results)>200:
                raise ValueError("more than 200 matches; narrow the query")
    results.sort(key=lambda r:(r["thread"],r["exchange"],r["role"]!="user"))
    return dict(status="matches" if results else "no_match",matches=results)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("query")
    p.add_argument("--role",choices=("any","user","assistant"),default="any")
    p.add_argument("--include-text",action="store_true")
    a=p.parse_args()
    try:
        m,_=read_json(a.manifest,100000)
        result=search(m,a.manifest.resolve().parent,a.query,a.role,a.include_text)
    except (OSError,ValueError,KeyError,TypeError,RecursionError):
        print("Input error: invalid query, transcript selection or local file.",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True,ensure_ascii=False))
    return int(result["status"]=="no_match")


if __name__=="__main__":
    sys.exit(main())
