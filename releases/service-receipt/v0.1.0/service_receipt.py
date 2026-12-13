"""ServiceReceipt: reconcile standalone ancillary AI service meters offline."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
UNITS={"search":"successful_request","fetch":"successful_request","ocr":"page","tts":"character","asr":"audio_millisecond"}
PACK={"search":1000,"fetch":1000,"ocr":1000,"tts":10000,"asr":3600000}
KEY=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}",re.ASCII)
DATE=re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})",re.ASCII)
MONEY=re.compile(r"[0-9]{1,9}(?:\.[0-9]{1,8})?",re.ASCII)
MAX_BYTES=8*1024*1024


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate JSON key.")
        d[k]=v
    return d


def obj(row,fields):
    if not isinstance(row,dict) or set(row)!=set(fields.split()):
        raise ValueError("Expected exactly these fields: "+fields)


def key(v):
    if not isinstance(v,str) or not KEY.fullmatch(v):
        raise ValueError("Expected an opaque identifier.")


def time(s):
    if not isinstance(s,str) or not DATE.fullmatch(s):
        raise ValueError("Timestamp requires seconds and an explicit offset.")
    return datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(timezone.utc)


def money(x):
    if not isinstance(x,str) or not MONEY.fullmatch(x):
        raise ValueError("Money must be a nonnegative decimal string up to eight decimal places.")
    return Fraction(x)


def load(b):
    if len(b)>MAX_BYTES:
        raise ValueError("Input exceeds 8 MiB.")
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique)


def source(x):
    from urllib.parse import urlsplit
    if not isinstance(x,str) or len(x)>600 or any(c.isspace() for c in x):
        raise ValueError("Expected a public source URL.")
    u=urlsplit(x)
    if u.scheme!="https" or not u.hostname or u.username is not None or u.password is not None or u.port not in (None,443):
        raise ValueError("Expected a public HTTPS source without credentials.")


def rounds(x,places):
    scale=10**places
    a=x*scale
    sign=-1 if a<0 else 1
    v=abs(a)
    q,r=divmod(v.numerator,v.denominator)
    if 2*r>=v.denominator:q+=1
    return q*sign


def display(n,places):
    if not places:return str(n)
    return ("-" if n<0 else "")+f"{abs(n)//10**places}.{abs(n)%10**places:0{places}d}"


def schedule(data):
    if not isinstance(data,list) or not 1<=len(data)<=300:
        raise ValueError("Provide 1–300 tariff revisions.")
    lookup=defaultdict(list); ids=set()
    for r in data:
        obj(r,"id provider service currency effective_from effective_until unit package_size amount source price_basis")
        key(r["id"]);key(r["provider"])
        if r["id"] in ids:raise ValueError("Duplicate tariff identifier.")
        ids.add(r["id"])
        sv=r["service"]
        if sv not in UNITS or r["unit"]!=UNITS[sv] or type(r["package_size"]) is not int or r["package_size"]!=PACK[sv]:
            raise ValueError("Tariff meter or package size differs from the supported service unit.")
        if not isinstance(r["currency"],str) or not re.fullmatch("[A-Z]{3}",r["currency"]):
            raise ValueError("Currency must be a three-letter code.")
        source(r["source"]);key(r["price_basis"])
        start,end=time(r["effective_from"]),time(r["effective_until"])
        if start>=end:raise ValueError("Tariff window must have positive duration.")
        lookup[r["provider"],sv].append((start,end,r,money(r["amount"])/PACK[sv]))
    for rows in lookup.values():
        rows.sort(key=lambda x:x[0])
        if any(b[0]<a[1] for a,b in zip(rows,rows[1:])):
            raise ValueError("Tariff revisions overlap.")
    return lookup


def statement(data):
    obj(data,"provider currency period_start period_end rounding_places totals")
    key(data["provider"])
    if not isinstance(data["currency"],str) or not re.fullmatch("[A-Z]{3}",data["currency"]):
        raise ValueError("Invalid statement currency.")
    a,b=time(data["period_start"]),time(data["period_end"])
    places=data["rounding_places"]
    if not a<b or type(places) is not int or not 0<=places<=6:
        raise ValueError("Invalid statement period or precision.")
    rates=data["totals"]
    if not isinstance(rates,dict) or set(rates)-set(UNITS):
        raise ValueError("Statement contains unsupported service totals.")
    checks={}
    for sv,val in rates.items():
        n=money(val)*10**places
        if n.denominator!=1:raise ValueError("Statement total uses more decimal places than declared.")
        checks[sv]=n.numerator
    return a,b,places,checks


def reconcile(rates_b,usage_b,statement_b):
    pricing=schedule(load(rates_b))
    bill=load(statement_b)
    start,end,places,charged=statement(bill)
    usage=load(usage_b)
    if not isinstance(usage,list) or len(usage)>25000:
        raise ValueError("Usage must contain at most 25,000 event records.")
    seen=set(); rows=[]; sums=defaultdict(Fraction); activity=set()
    for u in usage:
        obj(u,"id provider service at endpoint quantity successful")
        key(u["id"])
        if u["id"] in seen:raise ValueError("Duplicate usage event.")
        seen.add(u["id"])
        sv=u["service"];t=time(u["at"]);n=u["quantity"]
        if (not start<=t<end or u["provider"]!=bill["provider"] or sv not in UNITS or
                type(n) is not int or not 0<=n<=1_000_000_000 or type(u["successful"]) is not bool):
            raise ValueError("Event outside statement scope or invalid meter quantity.")
        if u["endpoint"]!="standalone":
            raise ValueError("Only standalone endpoints belong in this ledger; route embedded calls to token accounting.")
        if sv in ("search","fetch") and n!=1:
            raise ValueError("Each search or fetch event represents one request.")
        if sv not in ("search","fetch") and not u["successful"] and n!=0:
            raise ValueError("Failed volume events must declare zero billed units.")
        qty=n if u["successful"] else 0
        revision=next((r for r in pricing.get((u["provider"],sv),()) if r[0]<=t<r[1]),None)
        if revision is None:raise ValueError("No dated tariff covers this standalone event.")
        _,_,rate,unit_cost=revision
        if rate["currency"]!=bill["currency"]:raise ValueError("Tariff and statement currencies differ.")
        exact=qty*unit_cost
        sums[sv]+=exact;activity.add(sv)
        rows.append({"id":u["id"],"service":sv,"billable_units":qty,"meter":UNITS[sv],
                     "rate_id":rate["id"],"source":rate["source"],"price_basis":rate["price_basis"],
                     "exact_amount":str(exact)})
    items={}
    for sv in sorted(activity|set(charged)):
        calculated=rounds(sums[sv],places); recorded=charged.get(sv)
        status=("missing_statement_line" if calculated else "match") if recorded is None else "no_usage" if sv not in activity and recorded else "match" if recorded==calculated else "different"
        items[sv]={"calculated":display(calculated,places),"statement":display(recorded,places) if recorded is not None else None,
                   "difference":display(recorded-calculated,places) if recorded is not None else None,"status":status}
    return {"schema":"deepthan0ssnap.service-receipt.v1","attribution":ATTR,"currency":bill["currency"],
            "report_period":[bill["period_start"],bill["period_end"]],"rounding_places":places,
            "reconciled":all(x["status"]=="match" for x in items.values()),"services":items,
            "usage":sorted(rows,key=lambda x:x["id"]),"sha256":{"tariffs":sha256(rates_b).hexdigest(),
                "usage":sha256(usage_b).hexdigest(),"statement":sha256(statement_b).hexdigest()}}


def read_file(path):
    with Path(path).open("rb") as f:return f.read(MAX_BYTES+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("tariffs","usage","statement"):p.add_argument(n)
    a=p.parse_args()
    try:
        d=reconcile(*(read_file(x) for x in (a.tariffs,a.usage,a.statement)))
    except (ValueError,OSError,KeyError,TypeError,OverflowError,RecursionError) as e:
        p.exit(2,"service-receipt: "+str(e)+"\n")
    print(json.dumps(d,sort_keys=True,indent=2))
    return int(not d["reconciled"])


if __name__=="__main__":
    sys.exit(main())
