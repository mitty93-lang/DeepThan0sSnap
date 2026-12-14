"""Convert a narrow, typed CSV contract into JSONL without executing tools."""
from argparse import ArgumentParser
import csv
import io
import json
from pathlib import Path
import re
import sys


def schema(data):
    cols=data["columns"]
    if not isinstance(cols,list) or not 1<=len(cols)<=100:
        raise ValueError("1–100 column definitions required")
    fields={}
    for col in cols:
        name=col["name"]
        typ=col["type"]
        optional=col.get("nullable",False)
        if not isinstance(name,str) or re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}",name) is None or name in fields:
            raise ValueError("invalid or duplicate column name")
        if typ not in ("integer","boolean","string") or type(optional) is not bool:
            raise ValueError("unsupported type or nullable declaration")
        fields[name]=(typ,optional)
    return fields,dict(type="object",required=list(fields),additionalProperties=False,
                       properties={k:{"type":[typ,"null"] if optional else typ}
                                   for k,(typ,optional) in fields.items()})


def convert_csv(raw,fields):
    rows=csv.reader(io.StringIO(raw,newline=""),strict=True)
    if next(rows,None)!=list(fields): raise ValueError("header must match contract order exactly")
    output=[]
    for i,row in enumerate(rows,2):
        if len(row)!=len(fields) or len(output)>=10000:
            raise ValueError("bad CSV width or row count")
        cooked={}
        for (k,(typ,nullable)),v in zip(fields.items(),row):
            try:
                if len(v)>1000 or any(ord(c)<32 and c not in "\r\n\t" for c in v):
                    raise ValueError
                if not v and nullable:
                    cooked[k]=None
                elif typ=="string":
                    cooked[k]=v
                elif typ=="integer" and re.fullmatch(r"-?(0|[1-9][0-9]{0,14})",v):
                    cooked[k]=int(v)
                elif typ=="boolean" and v in ("true","false"):
                    cooked[k]=(v=="true")
                else:
                    raise ValueError
            except ValueError:
                raise ValueError(f"invalid typed value at row {i}, column {k}") from None
        output.append(cooked)
    if not output: raise ValueError("no input rows")
    return output


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(p,limit):
    with p.open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("oversize input")
    return raw.decode("utf-8")


def main():
    p=ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path)
    p.add_argument("csv",type=Path,nargs="?")
    p.add_argument("--json-schema",action="store_true")
    args=p.parse_args()
    try:
        fields,shape=schema(json.loads(read(args.contract,100000),object_pairs_hook=unique))
        if args.json_schema:
            if args.csv: raise ValueError("schema mode takes only the contract")
            result=json.dumps(shape,sort_keys=True,indent=2)+"\n"
        else:
            if not args.csv: raise ValueError("CSV file is required")
            rows=convert_csv(read(args.csv,2_000_000),fields)
            result="".join(json.dumps(row,ensure_ascii=False,separators=(",",":"))+"\n" for row in rows)
    except (OSError,TypeError,ValueError,KeyError,csv.Error,RecursionError) as e:
        print(f"Input error: {e}",file=sys.stderr)
        return 2
    print(result,end="")
    return 0


if __name__=="__main__":
    sys.exit(main())
