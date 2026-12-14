"""Compare supported JSON Schema argument contracts in both directions."""
import argparse
import json
from pathlib import Path

TYPES={"array","object","integer","number","string","boolean","null"}
DRAFT="https://json-schema.org/draft/2020-12/schema"


def ptr(p,k):
    return p+"/"+k.replace("~","~0").replace("/","~1")


def validate(s,p="",depth=0):
    if depth>32 or not isinstance(s,dict) or not isinstance(s.get("type"),str) or s["type"] not in TYPES:
        raise ValueError(f"{p or '/'}: unsupported schema type or nesting")
    t=s["type"]
    allowed={"type","title","description"}
    if not depth:
        allowed.add("$schema")
        if s.get("$schema",DRAFT)!=DRAFT:
            raise ValueError("use only Draft 2020-12")
    if t=="object":
        allowed|={"properties","required","additionalProperties"}
        prop=s.get("properties",{})
        req=s.get("required",[])
        if s.get("additionalProperties") is not False or not isinstance(prop,dict) or not isinstance(req,list) or any(not isinstance(x,str) for x in req) or len(set(req))!=len(req) or set(req)-prop.keys():
            raise ValueError(f"{p or '/'}: expected closed object with unique declared required fields")
        for k,v in prop.items():
            validate(v,ptr(p,k),depth+1)
    elif t=="array":
        allowed|={"items","minItems","maxItems"}
        for k in ("minItems","maxItems"):
            if k in s and (type(s[k])!=int or s[k]<0):
                raise ValueError(f"{p or '/'}: {k} must be a nonnegative integer")
        if "maxItems" in s and s.get("minItems",0)>s["maxItems"]:
            raise ValueError(f"{p or '/'}: impossible array length")
        validate(s.get("items"),p+"/[]",depth+1)
    elif t=="string":
        allowed.add("enum")
        if "enum" in s:
            e=s["enum"]
            if not isinstance(e,list) or not e or any(not isinstance(x,str) for x in e) or len(set(e))!=len(e):
                raise ValueError(f"{p or '/'}: enum must contain unique strings")
    if s.keys()-allowed:
        raise ValueError(f"{p or '/'}: unsupported keywords: "+", ".join(sorted(s.keys()-allowed)))
    if any(k in s and not isinstance(s[k],str) for k in ("title","description")):
        raise ValueError(f"{p or '/'}: title and description must be strings")


def incompatible(a,b,p="",location=()):
    def issue(kind):
        return {"schema_path":p, "location":list(location), "reason":kind}
    t,u=a["type"],b["type"]
    if t!=u:
        if (t,u)!=("integer","number"):
            yield issue("type_no_longer_accepted")
        return
    if t=="object":
        x,y=(s.get("properties",{}) for s in (a,b))
        for k in sorted(set(b.get("required",[]))-set(a.get("required",[]))):
            yield {"schema_path":ptr(p,k), "location":[*location,k], "reason":"new_required_property"}
        for k in sorted(x):
            child=ptr(p,k)
            if k not in y:
                yield {"schema_path":child,"location":[*location,k],"reason":"property_no_longer_accepted"}
            else:
                yield from incompatible(x[k],y[k],child,(*location,k))
    elif t=="array":
        m,n=(s.get("maxItems") for s in (a,b))
        if a.get("minItems",0)<b.get("minItems",0):
            yield issue("minimum_array_length_increased")
        if n is not None and (m is None or m>n):
            yield issue("maximum_array_length_decreased")
        if m!=0 and n!=0:
            yield from incompatible(a["items"],b["items"],p+"/[]",(*location,None))
    elif t=="string" and "enum" in b and ("enum" not in a or set(a["enum"])-set(b["enum"])):
        yield issue("allowed_strings_narrowed")


def compare(old,new):
    validate(old)
    validate(new)
    f=list(incompatible(old,new))
    r=list(incompatible(new,old))
    return {"accepts_all_old_arguments":not f,"accepts_all_new_arguments":not r,
            "old_to_new_findings":f,"new_to_old_findings":r}


def pairs(rows):
    result={}
    for k,v in rows:
        if k in result:
            raise ValueError(f"duplicate key {k!r}")
        result[k]=v
    return result


def load(path):
    def bad(_):
        raise ValueError("nonfinite number not permitted")
    with path.open("rb") as f:
        b=f.read(262145)
    if len(b)>262144:
        raise ValueError("input exceeds 256 KiB")
    return json.loads(b.decode("utf-8"),object_pairs_hook=pairs,parse_constant=bad)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old",type=Path)
    parser.add_argument("new",type=Path)
    opts=parser.parse_args()
    try:
        report=compare(load(opts.old),load(opts.new))
    except (ValueError,OSError,RecursionError) as e:
        parser.exit(2,f"contract error: {e}\n")
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(not report["accepts_all_old_arguments"])


if __name__=="__main__":
    raise SystemExit(main())
