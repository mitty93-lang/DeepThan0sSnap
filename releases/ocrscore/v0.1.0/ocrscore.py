"""Compare offline native OCR word sequences with keyed reference text."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import re
import sys
import unicodedata


def words(s):
    return unicodedata.normalize("NFC",s).casefold().split()


def scored(ref,hyp):
    # A DP cell contains total distance and deterministic S,D,I decomposition.
    top=[(j,0,0,j) for j in range(len(hyp)+1)]
    for i,r in enumerate(ref,1):
        row=[(i,0,i,0)]
        for j,h in enumerate(hyp,1):
            m,s,d,k=top[j-1]
            x,a,b,c=top[j]
            y,e,f,g=row[-1]
            eq=int(r!=h)
            row.append(min((m+eq,s+eq,d,k),(x+1,a,b+1,c),(y+1,e,f,g+1)))
        top=row
    return top[-1]


def read_native(t):
    out=defaultdict(list)
    seen=set()
    pages=set()
    rows=csv.DictReader(io.StringIO(t),delimiter="\t")
    fields={"level","page_num","block_num","par_num","line_num","word_num","text"}
    if rows.fieldnames is None or not fields<=set(rows.fieldnames) or len(rows.fieldnames)!=len(set(rows.fieldnames)):
        raise ValueError("required native TSV columns missing or duplicated")
    for r in rows:
        if None in r or r["text"] is None:
            raise ValueError("malformed TSV row")
        level=int(r["level"])
        if level not in (1,2,3,4,5): raise ValueError("invalid TSV level")
        page=int(r["page_num"])
        if page<1: raise ValueError("invalid page")
        pages.add(page)
        if level!=5: continue
        index=tuple(int(r[k]) for k in ("page_num","block_num","par_num","line_num","word_num"))
        if min(index)<1 or index in seen or not r["text"].strip():
            raise ValueError("invalid or duplicate word index")
        seen.add(index)
        if len(seen)>20000:
            raise ValueError("too many word rows")
        out[page].append((index,r["text"]))
    if not pages or len(pages)>1000:
        raise ValueError("1–1,000 pages required")
    return {p:[w for _,s in sorted(out[p]) for w in words(s)] for p in sorted(pages)}


def compare(ocr,ref):
    if not isinstance(ref,dict) or not 1<=len(ref)<=1000:
        raise ValueError("reference must contain numbered pages")
    oracle={}
    for p,s in ref.items():
        if not isinstance(p,str) or not re.fullmatch(r"[1-9][0-9]{0,6}",p) or not isinstance(s,str):
            raise ValueError("invalid reference page")
        oracle[int(p)]=words(s)
    results={}
    totals=[0,0,0,0,0]
    for p in sorted(set(oracle)|set(ocr)):
        rw,hw=oracle.get(p,[]),ocr.get(p,[])
        if len(rw)>1000 or len(hw)>1000:
            raise ValueError("1,000 words per page limit")
        if p not in oracle or p not in ocr:
            results[p]={"status":"unpaired","missing":"reference" if p not in oracle else "ocr"}
            continue
        n,s,d,i=scored(rw,hw)
        totals=[a+b for a,b in zip(totals,[len(rw),n,s,d,i])]
        results[p]=dict(status="compared",reference_words=len(rw),edits=n,substitutions=s,deletions=d,insertions=i)
    w,n,s,d,i=totals
    return dict(pages=results,reference_words=w,edits=n,substitutions=s,deletions=d,insertions=i,
                paired_word_error_rate=round(n/w,8) if w else None,
                status="hold" if n or not w or any(r["status"]=="unpaired" for r in results.values()) else "pass")


def read(path):
    with path.open("rb") as f: data=f.read(2_000_001)
    if len(data)>2_000_000: raise ValueError("input exceeds 2 MB")
    return data.decode("utf-8")


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError("duplicate reference key")
        d[k]=v
    return d


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("native",type=Path)
    p.add_argument("reference",type=Path)
    a=p.parse_args()
    try:
        r=compare(read_native(read(a.native)),json.loads(read(a.reference),object_pairs_hook=unique))
    except (OSError,ValueError,KeyError,TypeError,csv.Error,RecursionError):
        print("Input error: malformed or unreadable TSV/reference, or input exceeds bounds.",file=sys.stderr)
        return 2
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["status"]!="pass")


if __name__=="__main__":
    sys.exit(main())
