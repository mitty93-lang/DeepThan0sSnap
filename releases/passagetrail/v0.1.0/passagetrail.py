"""Find exact paragraphs and follow one annotated local reference hop."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata


def ident(x):
    if not isinstance(x,str) or re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}",x) is None:
        raise ValueError("invalid identifier")
    return x


def terms(s):
    return set(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",s).casefold()))


def collect(packet,query):
    seed,follow=terms(query["seed"]),terms(query["follow"])
    if not 1<=len(seed)<=20 or not 1<=len(follow)<=20:
        raise ValueError("each question step needs 1–20 distinct terms")
    docs=packet["sources"]
    if not isinstance(docs,list) or not 1<=len(docs)<=150:
        raise ValueError("source count exceeds limits")
    by_id={}
    for doc in docs:
        k,rev=ident(doc["id"]),ident(doc["revision"])
        if k in by_id: raise ValueError("duplicate source ID")
        parts=doc["paragraphs"]
        links=doc["local_refs"]
        if not isinstance(parts,list) or not 1<=len(parts)<=100 or not isinstance(links,list) or len(links)>40:
            raise ValueError("invalid paragraph or link list")
        if any(not isinstance(x,str) or not 1<=len(x)<=2000 or any(ord(c)<32 and c not in "\n\t" for c in x) for x in parts):
            raise ValueError("invalid exact paragraph text")
        links=[ident(x) for x in links]
        if len(links)!=len(set(links)) or k in links:
            raise ValueError("duplicated or self-referential link")
        by_id[k]=(rev,parts,links)
    for _,_,links in by_id.values():
        if any(k not in by_id for k in links):
            raise ValueError("source packet contains a dangling local reference")
    def extract(keys,needed):
        rows=[]
        for k in sorted(keys):
            rev,paragraphs,_=by_id[k]
            for index,s in enumerate(paragraphs,1):
                if needed<=terms(s):
                    rows.append(dict(source=k,revision=rev,paragraph=index,text=s,
                                     paragraph_sha256=sha256(s.encode()).hexdigest()))
                    if len(rows)>150:
                        raise ValueError("too many matches; narrow question")
        return rows
    starting=extract(by_id,seed)
    seeds={r["source"] for r in starting}
    origins={}
    for k in seeds:
        for dest in by_id[k][2]:
            if dest not in seeds:
                origins.setdefault(dest,set()).add(k)
    following=extract(origins,follow)
    for row in following:
        row["via"]=sorted(origins[row["source"]])
    return dict(seed_passages=starting,linked_passages=following,
                status="ready" if starting and following else "incomplete")


def strict(pairs):
    o={}
    for k,v in pairs:
        if k in o: raise ValueError("duplicate JSON property")
        o[k]=v
    return o


def read(p,maximum):
    with p.open("rb") as f: raw=f.read(maximum+1)
    if len(raw)>maximum: raise ValueError("input exceeds limit")
    return raw


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    p.add_argument("query",type=Path)
    p.add_argument("--packet-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.packet,2_000_000)
        hash=sha256(raw).hexdigest()
        if hash!=a.packet_sha256.lower(): raise ValueError("source packet digest mismatch")
        r=collect(json.loads(raw,object_pairs_hook=strict),json.loads(read(a.query,10000),object_pairs_hook=strict))
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        print(f"Input error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(dict(r,packet_sha256=hash),sort_keys=True,indent=2,ensure_ascii=False))
    return int(r["status"]!="ready")


if __name__=="__main__":
    sys.exit(main())
