#!/usr/bin/env python3
"""Evaluate a selected model endpoint against exact, reviewed route terms."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
IDENTITY = ("provider","product","deployment","endpoint","selected_region")
TERMS = ("hosting_region","processing_regions","retention_days","training_use","lifecycle",
         "reviewed_on","expires_on","contract_reference","source_url")
POLICY = ("approved_terms_sha256","hosting_regions","processing_regions","max_retention_days",
          "allow_training_use","allowed_lifecycles","max_review_age_days")
NAME = re.compile(r"[a-z0-9][a-z0-9._-]{0,89}\Z", re.ASCII)
HOST = re.compile(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\Z", re.ASCII)


def distinct(pairs):
    value = {}
    for key,item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key]=item
    return value


def read(path):
    with path.open("rb") as f:
        raw=f.read(2**20+1)
    if len(raw)>2**20:
        raise ValueError("JSON input exceeds 1 MiB")
    return json.loads(raw,object_pairs_hook=distinct),hashlib.sha256(raw).hexdigest()


def exact(d, keys, label):
    if not isinstance(d,dict) or set(d)!=set(keys):
        raise ValueError(f"{label}: required keys are {', '.join(keys)}")


def name(s):
    if not isinstance(s,str) or not NAME.fullmatch(s):
        raise ValueError("invalid normalized identifier")
    return s


def url(s):
    if (not isinstance(s,str) or len(s)>2048 or
            any(not 33<=ord(c)<127 or c in "\\" for c in s)):
        raise ValueError("HTTPS URL must contain printable ASCII without spaces")
    p=urlsplit(s)
    parts=p.netloc.split(":")
    if (p.scheme!="https" or len(parts)>2 or not HOST.fullmatch(parts[0]) or
            ".." in parts[0] or p.username is not None or p.password is not None or
            p.query or p.fragment or s.endswith(("?","#")) or
            (len(parts)==2 and (not parts[1].isdigit() or not 1<=int(parts[1])<=65535))):
        raise ValueError("expected HTTPS URL without user info, query or fragment")
    if "//" in p.path or any(x in (".","..") for x in p.path.split("/")):
        raise ValueError("URL path must not include empty segments or traversal")
    return s


def int_in(v,label,upper=36500):
    if type(v)!=int or not 0<=v<=upper:
        raise ValueError(f"{label} must be a nonnegative integer up to {upper}")
    return v


def string_set(value,label):
    if not isinstance(value,list) or not 1<=len(value)<=100:
        raise ValueError(f"{label} must be a nonempty array")
    ids={name(x) for x in value}
    if len(ids)!=len(value):
        raise ValueError(f"{label} contains duplicates")
    return ids


def day(raw):
    if not isinstance(raw,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",raw):
        raise ValueError("dates must use YYYY-MM-DD")
    return date.fromisoformat(raw)


def endpoint(record):
    for k in IDENTITY:
        (url if k=="endpoint" else name)(record[k])


def evaluate(route, terms, digest, policy, as_of):
    exact(route,IDENTITY,"deployment")
    exact(terms,IDENTITY+TERMS,"terms")
    exact(policy,POLICY,"policy")
    endpoint(route);endpoint(terms)
    url(terms["source_url"])
    if (not isinstance(terms["contract_reference"],str) or
            not terms["contract_reference"].strip() or len(terms["contract_reference"])>180 or
            any(ord(c)<32 or ord(c)==127 for c in terms["contract_reference"])):
        raise ValueError("contract_reference must identify a reviewed agreement or terms revision")
    hosting=name(terms["hosting_region"])
    processing=string_set(terms["processing_regions"],"terms.processing_regions")
    allowed_hosting=string_set(policy["hosting_regions"],"policy.hosting_regions")
    allowed_processing=string_set(policy["processing_regions"],"policy.processing_regions")
    allowed_lifecycles=string_set(policy["allowed_lifecycles"],"policy.allowed_lifecycles")
    lifecycle=name(terms["lifecycle"])
    allowed_types={"general","preview","deprecated"}
    if lifecycle not in allowed_types or not allowed_lifecycles<=allowed_types:
        raise ValueError("invalid lifecycle")
    ret=int_in(terms["retention_days"],"retention_days")
    cap=int_in(policy["max_retention_days"],"max_retention_days")
    max_age=int_in(policy["max_review_age_days"],"max_review_age_days",3650)
    if type(terms["training_use"])!=bool or type(policy["allow_training_use"])!=bool:
        raise ValueError("training_use and allow_training_use must be booleans")
    for region in allowed_hosting|allowed_processing|processing|{hosting,terms["selected_region"]}:
        if region in {"all","any","global","unknown","worldwide","unspecified"}:
            raise ValueError("explicit named regions required")
    pin=policy["approved_terms_sha256"]
    if not isinstance(pin,str) or not re.fullmatch(r"[a-f0-9]{64}",pin):
        raise ValueError("approved_terms_sha256 must pin exact reviewed terms bytes")
    reviewed,expires=day(terms["reviewed_on"]),day(terms["expires_on"])
    if expires<reviewed:
        raise ValueError("expiry precedes review")
    codes=[]
    if digest!=pin:
        codes.append("terms_digest_not_approved")
    codes.extend("route_mismatch:"+k for k in IDENTITY if route[k]!=terms[k])
    if not reviewed<=as_of<=expires:
        codes.append("terms_not_in_effect")
    if (as_of-reviewed).days>max_age:
        codes.append("review_too_old")
    if hosting not in allowed_hosting:
        codes.append("hosting_region_not_allowed")
    if not processing<=allowed_processing:
        codes.append("processing_region_not_allowed")
    if ret>cap:
        codes.append("retention_too_long")
    if terms["training_use"] and not policy["allow_training_use"]:
        codes.append("training_use_not_allowed")
    if lifecycle not in allowed_lifecycles:
        codes.append("lifecycle_not_allowed")
    return {"schema":"region-clasp.decision/v1","as_of":as_of.isoformat(),"allowed":not codes,
            "reasons":codes,"terms_sha256":digest}


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("deployment",type=Path)
    p.add_argument("terms",type=Path)
    p.add_argument("policy",type=Path)
    p.add_argument("--as-of",help="evaluate a recorded decision date; default is today's UTC date")
    a=p.parse_args()
    try:
        from datetime import datetime,timezone
        as_of=day(a.as_of) if a.as_of is not None else datetime.now(timezone.utc).date()
        deployment,route_digest=read(a.deployment)
        terms,digest=read(a.terms)
        policy,pin=read(a.policy)
        out=evaluate(deployment,terms,digest,policy,as_of)
        out["policy_sha256"]=pin
        out["deployment_sha256"]=route_digest
        print(json.dumps(out,indent=2,sort_keys=True))
        return 0 if out["allowed"] else 1
    except (OSError,UnicodeError,json.JSONDecodeError,RecursionError) as exc:
        print(f"RegionClasp: unreadable or malformed input ({type(exc).__name__})",file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"RegionClasp: {exc}",file=sys.stderr)
        return 2


if __name__=="__main__":
    raise SystemExit(main())
