"""DeepThan0sSnap catalogue intake and JSONL export (MIT).
Framework credit: Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
LIMIT=8*1024*1024
COLLECTIONS={"domains":"domain","capabilities":"capability","offerings":"offering",
             "workstreams":"workstream","development_queue":"development"}
PREFIX={"domain":"D","capability":"CAP","offering":"OFF","workstream":"WS","development":"DEV","source":"EVD"}
FIELDS=("domain_ids","offering_ids","capability_ids","development_ids","evidence_ids","workstream_ids",
        "linked_ids","supports_record_ids","candidate_dev_ids")


def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def parse(path):
    with Path(path).open("rb") as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError("input exceeds 8 MiB")
    return json.loads(b,object_pairs_hook=unique),hashlib.sha256(b).hexdigest()


def label(x):
    if type(x) is not str or not 1<=len(x.strip())<=250 or any(ord(k)<32 for k in x):
        raise ValueError("invalid record label")
    return x.strip()


def ident(s,kind=None):
    p=PREFIX[kind] if kind else "(?:D|CAP|OFF|WS|DEV|EVD)"
    if type(s) is not str or not re.fullmatch(r"DS-"+p+r"-[0-9]{2,4}(?:-[0-9]{2})?",s):
        raise ValueError("invalid stable ID")
    return s


def locator(u):
    if type(u) is not str or not 1<=len(u)<=2048 or any(ord(c)<33 or ord(c)>126 for c in u) or "\\" in u:
        raise ValueError("invalid source locator")
    s=urlsplit(u)
    if (s.scheme!="https" or not s.hostname or not re.fullmatch(r"[A-Za-z0-9.-]+",s.hostname)
        or s.username or s.password or s.query or s.port is not None):
        raise ValueError("expected an HTTPS source locator without credentials, ports or query strings")
    return u


def batch(value):
    if type(value) is not list or len(value)>20_000 or any(type(x) is not dict for x in value):
        raise ValueError("expected a bounded collection of records")
    return value


def merge(cat,sources,cat_hash,source_hash):
    if type(cat) is not dict or cat.get("schema")!="deepseek-market-catalogue-v1" or type(sources) is not dict or sources.get("schema")!="deepseek-evidence-register-v1":
        raise ValueError("expected matching DeepSeek catalogue and source-register schemas")
    if cat.get("project")!=sources.get("project") or cat.get("version")!=sources.get("version"):
        raise ValueError("catalogue and source register identity or version differ")
    raw_date=cat.get("snapshot_date")
    if date.fromisoformat(raw_date).isoformat()!=raw_date:
        raise ValueError("snapshot must be an ISO calendar date")
    combined={}
    def add(row,kind):
        k=ident(row.get("id"),kind)
        if k in combined:raise ValueError("duplicate stable ID")
        related=set()
        for f in FIELDS:
            if f in row:
                m=row[f]
                if type(m) is not list or len(m)>20_000:raise ValueError("invalid linked-record list")
                related.update(ident(v) for v in m)
        if "domain_id" in row:related.add(ident(row["domain_id"],"domain"))
        v={"id":k,"kind":kind,"label":label(row.get("name",row.get("title"))),"related_ids":sorted(related)}
        if kind in ("source","offering"):
            v["provider"]=label(row.get("provider",row.get("publisher")))
        if kind=="source":
            v["url"]=locator(row.get("url"))
            v["verification"]="handoff_reference"
        combined[k]=v
    for key,kind in COLLECTIONS.items():
        for row in batch(cat.get(key)): add(row,kind)
    for row in batch(sources.get("records")):add(row,"source")
    return validated({"schema":"deepthan0ssnap.intake.v1","snapshot":raw_date,"input_version":label(cat.get("version")),
                      "input_sha256":{"catalogue":cat_hash,"sources":source_hash},
                      "records":[combined[k] for k in sorted(combined)]})


def validated(doc):
    if type(doc) is not dict or doc.get("schema")!="deepthan0ssnap.intake.v1":
        raise ValueError("expected normalized DeepThan0sSnap snapshot")
    records={}
    for r in batch(doc.get("records")):
        k=r.get("kind")
        if type(k) is not str or k not in PREFIX:raise ValueError("unknown record kind")
        rid=ident(r.get("id"),k);label(r.get("label"))
        if rid in records:raise ValueError("duplicate stable ID")
        names={"id","kind","label","related_ids"}
        if k in ("source","offering"):label(r.get("provider"));names.add("provider")
        if k=="source":
            locator(r.get("url"));names|={"url","verification"}
            if r.get("verification")!="handoff_reference":raise ValueError("unknown source verification state")
        ids=r.get("related_ids")
        if set(r)!=names or type(ids) is not list or len(ids)>20_000 or len(set(ident(i) for i in ids))!=len(ids):
            raise ValueError("unexpected record or malformed links")
        records[rid]=r
    broken=sorted({i for r in records.values() for i in r["related_ids"] if i not in records})
    if broken:raise ValueError("unresolved IDs: "+", ".join(broken[:12]))
    if not records:raise ValueError("empty normalized snapshot")
    return doc


def export(doc,kind=None,provider=None,with_sources=False):
    out=validated(doc)["records"]
    rows=[r for r in out if (not kind or r["kind"]==kind) and
             (not provider or provider.casefold() in r.get("provider","").casefold())]
    if with_sources:
        src={r["id"]:r for r in out if r["kind"]=="source"}
        rows=[{**r,"sources":[{"id":i,"url":src[i]["url"],"verification":src[i]["verification"]} for i in sorted(r["related_ids"]) if i in src]} for r in rows]
    return "\n".join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")) for r in sorted(rows,key=lambda r:r["id"]))+("\n" if rows else "")


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    im=sub.add_parser("normalize");im.add_argument("catalogue");im.add_argument("sources")
    ex=sub.add_parser("export");ex.add_argument("snapshot")
    ex.add_argument("--kind",choices=sorted(PREFIX));ex.add_argument("--provider");ex.add_argument("--with-sources",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="normalize":
            c,ch=parse(a.catalogue);s,sh=parse(a.sources)
            print(json.dumps(merge(c,s,ch,sh),ensure_ascii=False,sort_keys=True,indent=2))
        else: print(export(parse(a.snapshot)[0],a.kind,a.provider,a.with_sources),end="")
    except (OSError,ValueError,TypeError,RecursionError) as e:p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
