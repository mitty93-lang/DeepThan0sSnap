"""Pack whole UTF-8 text blocks into ordered bounded pieces."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


def pack(raw, budget):
    if type(budget) is not int or not 16<=budget<=100000:
        raise ValueError("byte budget must be 16–100,000")
    raw.decode("utf-8")
    if not raw.strip():
        raise ValueError("document is empty")
    # Preserve delimiters verbatim; each match closes a block.
    splits=[0]
    for m in re.finditer(rb"(?:\r\n|\n)(?:[ \t]*(?:\r\n|\n))+",raw):
        splits.append(m.end())
    if splits[-1]!=len(raw): splits.append(len(raw))
    if len(splits)>10001: raise ValueError("too many document blocks")
    chunks=[]
    start=0
    prior=0
    def append(a,b):
        data=raw[a:b]
        chunks.append(dict(index=len(chunks)+1,start_byte=a,end_byte=b,byte_count=len(data),
                           sha256=sha256(data).hexdigest(),text=data.decode("utf-8")))
    for i,(a,b) in enumerate(zip(splits,splits[1:]),1):
        if b-a>budget:
            raise ValueError(f"whole block {i} exceeds byte budget")
        if b-start>budget:
            append(start,prior)
            start=prior
        prior=b
    append(start,prior)
    return dict(source_sha256=sha256(raw).hexdigest(),source_bytes=len(raw),
                byte_budget=budget,chunks=chunks)


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("document",type=Path)
    p.add_argument("--chunk-bytes",type=int,required=True)
    a=p.parse_args()
    try:
        with a.document.open("rb") as f: raw=f.read(2_000_001)
        if len(raw)>2_000_000: raise ValueError("input exceeds 2 MB")
        result=pack(raw,a.chunk_bytes)
    except (OSError,ValueError,TypeError,RecursionError) as e:
        print(f"Input error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
