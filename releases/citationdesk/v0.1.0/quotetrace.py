"""Pin and verify local excerpt citation byte ranges."""
import argparse
import hashlib
import json
from pathlib import Path
import re

IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}\Z")
HEX=re.compile(r"[0-9a-f]{64}\Z")
SOURCE="deepthan0ssnap.citespindle.v1"
MANIFEST="deepthan0ssnap.quotetrace.v1"
BASE="https://en.wikipedia.org/w/index.php?oldid="


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def ident(k):
    return isinstance(k,str) and bool(IDENT.fullmatch(k))


def hexdigest(k):
    return isinstance(k,str) and bool(HEX.fullmatch(k))


def integer(k):
    return type(k) is int and 0<=k<2**64


def strict_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def loads(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=strict_pairs)


def parse_packet(raw):
    packet=loads(raw)
    if not isinstance(packet,dict) or packet.get("schema")!=SOURCE:
        raise ValueError("not a CiteSpindle v1 packet")
    src,failures=packet.get("sources"),packet.get("failures")
    if not isinstance(src,list) or not 1<=len(src)<=50 or not isinstance(failures,list):
        raise ValueError("expected 1–50 sources and a failures list")
    allowed={}
    for row in src:
        if not isinstance(row,dict):
            raise ValueError("invalid source record")
        rev,stage,parent,quote=(row.get(k) for k in ("revision","stage","from_revision","excerpt"))
        if not integer(rev) or not rev or rev in allowed or row.get("revision_url")!=BASE+str(rev):
            raise ValueError("invalid, duplicated, or mismatched source revision")
        if not isinstance(quote,str) or not 1<=len(quote.encode("utf-8"))<=16384:
            raise ValueError("missing or oversized excerpt")
        if stage=="follow_up":
            if not integer(parent) or parent not in allowed or allowed[parent]["stage"]=="follow_up":
                raise ValueError("follow-up needs an earlier direct or search parent")
        elif stage not in ("direct_url","search") or parent is not None:
            raise ValueError("invalid retrieval stage or root parent")
        allowed[rev]={"stage":stage,"parent":parent,"text":quote.encode("utf-8"),
                      "url":row["revision_url"]}
    return allowed,len(failures)


def rows(obj,verification=False):
    if not isinstance(obj,list) or not 1<=len(obj)<=500:
        raise ValueError("expected 1–500 quote selections")
    keys={"id","revision","start_byte","end_byte"}|({"quote_sha256","parent_revision"} if verification else set())
    seen=set()
    for r in obj:
        if not isinstance(r,dict) or set(r)!=keys or not ident(r["id"]) or r["id"] in seen:
            raise ValueError("invalid or duplicate quote selection ID or fields")
        if any(not integer(r[k]) for k in ("revision","start_byte","end_byte")) or not r["revision"] or r["end_byte"]<=r["start_byte"]:
            raise ValueError("invalid revision or empty/reversed byte range")
        if verification and (not hexdigest(r["quote_sha256"]) or (r["parent_revision"] is not None and not integer(r["parent_revision"]))):
            raise ValueError("invalid manifest SHA or parent")
        seen.add(r["id"])
        yield r


def selected(source,row):
    a,b=row["start_byte"],row["end_byte"]
    if b>len(source["text"]):
        raise ValueError("range_exceeds_excerpt")
    picked=source["text"][a:b]
    try:
        picked.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("range_splits_utf8_character") from exc
    return digest(picked)


def pin(raw, selections):
    index,_=parse_packet(raw)
    if not isinstance(selections,dict) or set(selections)!={"quotes"}:
        raise ValueError("expected quotes in selection file")
    out=[]
    for row in rows(selections["quotes"]):
        src=index.get(row["revision"])
        if src is None:
            raise ValueError("selection revision not in packet")
        out.append({**row,"quote_sha256":selected(src,row),"parent_revision":src["parent"]})
    return {"schema":MANIFEST,"packet_sha256":digest(raw),"quotes":out}


def verify(raw,manifest):
    if not isinstance(manifest,dict) or set(manifest)!={"schema","packet_sha256","quotes"} or manifest["schema"]!=MANIFEST or not hexdigest(manifest["packet_sha256"]):
        raise ValueError("invalid QuoteTrace manifest")
    work=list(rows(manifest["quotes"],True))
    if digest(raw)!=manifest["packet_sha256"]:
        return {"valid":False,"packet_matches":False,"reason":"packet_sha256_mismatch","quotes":[]}
    index,failed=parse_packet(raw)
    report=[]
    for r in work:
        problems=[]
        src=index.get(r["revision"])
        if src is None:
            problems.append("unknown_revision")
        else:
            if src["parent"]!=r["parent_revision"]:
                problems.append("parent_revision_mismatch")
            try:
                if selected(src,r)!=r["quote_sha256"]:
                    problems.append("quote_digest_mismatch")
            except ValueError as e:
                problems.append(str(e))
        report.append({"id":r["id"],"revision":r["revision"],"problems":problems,
                       "revision_url":src["url"] if src and not problems else None})
    return {"valid":not any(r["problems"] for r in report),"packet_matches":True,
            "capture_failures":failed,"quotes":report}


def bounded(p):
    with p.open("rb") as f:
        b=f.read(1048577)
    if len(b)>1048576:
        raise ValueError("input exceeds 1 MiB")
    return b


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=("pin","verify"))
    p.add_argument("packet",type=Path)
    p.add_argument("selection_or_manifest",type=Path)
    a=p.parse_args()
    try:
        raw=bounded(a.packet)
        data=loads(bounded(a.selection_or_manifest))
        result=(pin if a.mode=="pin" else verify)(raw,data)
        print(json.dumps(result,indent=2,sort_keys=True))
        return int(result.get("valid") is False)
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"citation error: {e}\n")


if __name__=="__main__":
    raise SystemExit(main())
