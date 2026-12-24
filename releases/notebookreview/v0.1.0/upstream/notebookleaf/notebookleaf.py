"""Build a standalone inert HTML reading copy of selected notebook narrative."""
from argparse import ArgumentParser
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import sys


def k(v):
    if not isinstance(v,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",v):
        raise ValueError("bad cell ID")
    return v


def text(value,limit):
    if not isinstance(value,str) or len(value)>limit or any(ord(x)<32 and x not in "\n\t\r" for x in value):
        raise ValueError("invalid source text")
    return value


def reading_copy(note,pin):
    if type(note["nbformat"]) is not int or note["nbformat"]!=4:
        raise ValueError("expected notebook format 4")
    title=text(pin["title"],120)
    if not title.strip() or not isinstance(pin["cells"],list) or not 1<=len(pin["cells"])<=200:
        raise ValueError("invalid title or cell selection")
    wanted=[k(x) for x in pin["cells"]]
    if len(wanted)!=len(set(wanted)):
        raise ValueError("duplicated selected cell")
    source=note["cells"]
    if not isinstance(source,list) or len(source)>3000:
        raise ValueError("notebook cell count out of range")
    cells={}
    for cell in source:
        if not isinstance(cell,dict) or "id" not in cell:
            raise ValueError("cells must include stable IDs")
        name=k(cell["id"])
        if name in cells:
            raise ValueError("duplicate notebook cell ID")
        cells[name]=cell
    body=[]
    for name in wanted:
        if name not in cells or cells[name].get("cell_type")!="markdown":
            raise ValueError("selection is missing or not a Markdown cell")
        value=cells[name]["source"]
        if isinstance(value,list):
            if any(not isinstance(x,str) for x in value):
                raise ValueError("invalid Markdown source list")
            value="".join(value)
        value=text(value,50000).replace("\r\n","\n").replace("\r","\n")
        body.append(f'<section data-cell="{name}"><h2>{name}</h2><pre>{escape(value)}</pre></section>\n')
    e=escape(title)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">\n'
            f'<title>{e}</title>\n'
            '<style>body{font-family:system-ui,sans-serif;max-width:70ch;margin:2rem auto;padding:1rem}'
            'section{border-bottom:1px solid #777;padding-bottom:1rem}'
            'pre{white-space:pre-wrap;overflow-wrap:anywhere}</style></head>\n'
            f'<body><main><h1>{e}</h1>\n'+''.join(body)+'</main></body></html>\n')


def unique(pairs):
    d={}
    for a,b in pairs:
        if a in d: raise ValueError("duplicate JSON property")
        d[a]=b
    return d


def read(p,size):
    with p.open("rb") as f: b=f.read(size+1)
    if len(b)>size: raise ValueError("oversized input")
    return b


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("notebook",type=Path)
    p.add_argument("selection",type=Path)
    a=p.parse_args()
    try:
        raw=read(a.notebook, 3_000_000)
        r=json.loads(read(a.selection,100000),object_pairs_hook=unique)
        if r["notebook_sha256"]!=sha256(raw).hexdigest():
            raise ValueError("notebook digest mismatch")
        output=reading_copy(json.loads(raw,object_pairs_hook=unique),r)
    except (OSError,ValueError,TypeError,KeyError,RecursionError):
        print("Input error: invalid notebook, wrong digest, or unsuitable cell selection.",file=sys.stderr)
        return 2
    print(output,end="")
    return 0


if __name__=="__main__":
    sys.exit(main())
