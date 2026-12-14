"""Verify that a prepared copy implements exactly the reviewed redactions."""
from argparse import ArgumentParser
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re
import sys

MARKERS={"identifier":"[IDENTIFIER REDACTED]","contact":"[CONTACT REDACTED]",
         "note":"[NOTE REDACTED]"}


def verify(original,candidate,review):
    pin=review["original_sha256"]
    if not isinstance(pin,str) or re.fullmatch(r"[0-9a-f]{64}",pin) is None:
        raise ValueError("invalid reviewed source SHA-256")
    if not hmac.compare_digest(pin,sha256(original).hexdigest()):
        raise ValueError("reviewed source digest mismatch")
    source=original.decode("utf-8")
    candidate.decode("utf-8")
    rows=review["spans"]
    if not isinstance(rows,list) or not 1<=len(rows)<=5000:
        raise ValueError("1 to 5,000 reviewed spans required")
    spans=[]
    ids=set()
    for row in rows:
        k=row["id"]
        if not isinstance(k,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}",k) or k in ids:
            raise ValueError("invalid or duplicate redaction ID")
        ids.add(k)
        start,end=row["start"],row["end"]
        if type(start) is not int or type(end) is not int or not 0<=start<end<=len(source):
            raise ValueError("invalid code-point span")
        mark=row["marker"]
        if not isinstance(mark,str) or mark not in MARKERS:
            raise ValueError("unknown reviewed marker")
        if source[start:end]==MARKERS[mark]:
            raise ValueError("reviewed span would be a no-op")
        spans.append((start,end,k,mark))
    parts=[]
    cursor=0
    counts={k:0 for k in MARKERS}
    for start,end,k,mark in sorted(spans):
        if start<cursor: raise ValueError("reviewed redaction spans overlap")
        parts.extend((source[cursor:start],MARKERS[mark]))
        counts[mark]+=1
        cursor=end
    parts.append(source[cursor:])
    expected="".join(parts).encode("utf-8")
    equal=hmac.compare_digest(expected,candidate)
    return dict(status="pass" if equal else "hold",spans_reviewed=len(spans),marker_counts=counts,
                findings=[] if equal else ["candidate_differs_from_exact_reviewed_redactions"])


def read(path,limit):
    with path.open("rb") as f: data=f.read(limit+1)
    if len(data)>limit: raise ValueError("input exceeds size limit")
    return data


def strict(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("review",type=Path)
    p.add_argument("original",type=Path)
    p.add_argument("candidate",type=Path)
    args=p.parse_args()
    try:
        result=verify(read(args.original,1_000_000),read(args.candidate,2_000_000),
                      json.loads(read(args.review,1_000_000),object_pairs_hook=strict))
    except UnicodeError:
        print("Input error: files must be UTF-8.",file=sys.stderr)
        return 2
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print("Input error: invalid or unreadable review/input, or original does not match the reviewed digest.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(result["status"]!="pass")


if __name__=="__main__":
    sys.exit(main())
