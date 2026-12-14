"""Merge a reviewed local text draft and a current copy without overwriting."""
import argparse
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import sys

CAP=128*1024
BOM=b"\xef\xbb\xbf"


def parse(b):
    if len(b)>CAP:
        raise ValueError("file exceeds 128 KiB")
    have=b.startswith(BOM)
    text=b.decode("utf-8-sig")
    if any(ord(c)<32 and c not in "\r\n\t" for c in text):
        raise ValueError("expected plain text, not binary or control characters")
    if "\r" in text.replace("\r\n",""):
        raise ValueError("bare carriage return")
    has_crlf="\r\n" in text
    has_lf="\n" in text.replace("\r\n","")
    if has_crlf and has_lf:
        raise ValueError("mixed newline styles")
    profile="CRLF" if has_crlf else "LF" if has_lf else None
    norm=text.replace("\r\n","\n")
    pieces=norm.split("\n")
    lines=[p+"\n" for p in pieces[:-1]]+([pieces[-1]] if pieces[-1] else [])
    if len(lines)>1000:
        raise ValueError("file exceeds 1000 lines")
    return lines,profile,have


def edits(original,other):
    return [(a,b,tuple(other[c:d])) for code,a,b,c,d in SequenceMatcher(a=original,b=other,autojunk=False).get_opcodes() if code!="equal"]


def overlaps(x,y):
    a,b,_=x
    c,d,_=y
    if a==b and c==d:
        return a==c
    if a==b:
        return c<a<d
    if c==d:
        return a<c<b
    return max(a,c)<min(b,d)


def ambiguity(base,change):
    a,b,_=change
    start,end=max(0,a-1),min(len(base),b+1)
    # Empty base is unambiguous; otherwise a repeated neighboring line span
    # means this line-level identification deserves human review.
    span=base[start:end]
    if not span: return False
    return any(i!=start and base[i:i+len(span)]==span for i in range(len(base)-len(span)+1))


def digest(s):
    return hashlib.sha256(s).hexdigest()


def merge(base,reviewed,current):
    a,pa,ba=parse(base)
    b,pb,bb=parse(reviewed)
    c,pc,bc=parse(current)
    if len({x for x in (pa,pb,pc) if x is not None})>1 or len({ba,bb,bc})>1:
        raise ValueError("inputs must use consistent line endings and BOM")
    left=edits(a,b)
    right=edits(a,c)
    code=lambda e:list(e[:2])
    issues=[]
    combined=sorted(set(left+right),key=lambda e:(e[0],e[1]))
    if left!=right and left and right:
        for x in left:
            for y in right:
                if x!=y and overlaps(x,y):
                    issues.append({"reason":"overlap","reviewed_range":code(x),"current_range":code(y)})
        for mode,these,other in (("reviewed",left,right),("current",right,left)):
            for e in these:
                if e not in other and ambiguity(a,e):
                    issues.append({"reason":"repeated_base_context","branch":mode,"base_range":code(e)})
    receipt={"base_sha256":digest(base),"reviewed_sha256":digest(reviewed),"current_sha256":digest(current),
             "reviewed_edit_count":len(left),"current_edit_count":len(right),
             "conflicts":issues,"clean_merge":not issues}
    if issues:
        return receipt,None
    result=[]
    pos=0
    for x,y,r in combined:
        result.extend(a[pos:x])
        result.extend(r)
        pos=y
    result.extend(a[pos:])
    text="".join(result)
    if pc=="CRLF" or (pc is None and "CRLF" in (pa,pb)):
        text=text.replace("\n","\r\n")
    data=(BOM if bc else b"")+text.encode("utf-8")
    if len(data)>CAP:
        raise ValueError("merged result exceeds 128 KiB")
    receipt["merged_sha256"]=digest(data)
    return receipt,data


def read(p):
    with p.open("rb") as f:
        return f.read(CAP+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","reviewed","current","output"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    try:
        info,b=merge(read(a.base),read(a.reviewed),read(a.current))
        if b is not None:
            with a.output.open("xb") as out:
                out.write(b)
        print(json.dumps(info,indent=2,sort_keys=True))
        return int(b is None)
    except (OSError,ValueError,RecursionError):
        p.exit(2,"merge error: invalid input, inconsistent encoding, or output exists\n")


if __name__=="__main__":
    raise SystemExit(main())
