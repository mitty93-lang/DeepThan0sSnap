"""PromptPrivacy: deterministic local safety signals for a model integration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MAX=4*1024*1024
MAX_LINE=64*1024
RECORDS=5000
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}",re.ASCII)
RANK={"allow":0,"redact":1,"review":2,"refuse":3}
EMAIL=re.compile(r"(?<![A-Z0-9.!_%+-])[A-Z0-9.!_%+-]{1,64}@[A-Z0-9-]{1,63}(?:\.[A-Z0-9-]{1,63}){0,4}\.[A-Z]{2,24}(?![A-Z0-9-]|\.[A-Z0-9-])",re.ASCII|re.IGNORECASE)
CARD=re.compile(r"(?<![0-9])[0-9](?:[- ]?[0-9]){12,18}(?![- ]?[0-9])")


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate JSON member.")
        d[k]=v
    return d


def parse(raw,n):
    if len(raw)>n:raise ValueError("Input exceeds format size limit.")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def key(x):
    if not isinstance(x,str) or not ID.fullmatch(x):raise ValueError("Expected an opaque ID.")
    return x


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC",text).casefold().split())


def compile_policy(raw):
    d=parse(raw,512*1024)
    if not isinstance(d,dict) or set(d)!={"policy_id","rules"} or not isinstance(d["rules"],list) or not 1<=len(d["rules"])<=100:
        raise ValueError("Expected a policy ID and 1–100 rules.")
    out=[];seen=set()
    for row in d["rules"]:
        if not isinstance(row,dict):
            raise ValueError("Invalid rule.")
        rid=key(row.get("id")); scope=row.get("scope"); reaction=row.get("action"); kind=row.get("kind")
        if rid in seen or scope not in ("input","output","both") or reaction not in ("redact","review","refuse"):
            raise ValueError("Duplicate rule ID or unknown scope or action.")
        seen.add(rid)
        fields={"id","scope","action","kind"}
        if kind=="literal":
            if set(row)!=fields|{"phrase"} or not isinstance(row["phrase"],str) or not 3<=len(normalize(row["phrase"]))<=160 or reaction=="redact":
                raise ValueError("Literal rules need a 3–160 character phrase and a review or refuse action.")
            expr=re.compile(r"(?<!\w)"+re.escape(normalize(row["phrase"]))+r"(?!\w)")
        elif kind in ("email","payment_card") and set(row)==fields:
            expr=EMAIL if kind=="email" else CARD
        else:
            raise ValueError("Unknown detector or rule field.")
        out.append((rid,scope,reaction,kind,expr))
    return key(d["policy_id"]),out


def luhn(s):
    digits=[int(c) for c in s if c.isascii() and c.isdigit()]
    if not 13<=len(digits)<=19 or len(set(digits))==1:return False
    return sum((2*n-9 if n>4 else 2*n) if i%2 else n for i,n in enumerate(reversed(digits)))%10==0


def redact(text,spans):
    merged=[]
    for a,b in sorted(spans):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else:
            merged.append((a,b))
    parts=[];pos=0
    for a,b in merged:
        parts.extend((text[pos:a],"[REDACTED]"))
        pos=b
    parts.append(text[pos:])
    return "".join(parts)


def inspect(row,rules,emit=False):
    if not isinstance(row,dict) or set(row)!={"id","direction","text"}:
        raise ValueError("Record requires id, direction and text.")
    rid=key(row["id"]);direction=row["direction"];text=row["text"]
    if direction not in ("input","output") or not isinstance(text,str) or len(text)>MAX_LINE:
        raise ValueError("Invalid direction or text size.")
    if any(0xd800<=ord(c)<=0xdfff for c in text):
        raise ValueError("Malformed Unicode text.")
    matched=[];spans=[];decision="allow"
    normalized=normalize(text)
    for name,scope,reaction,kind,expr in rules:
        if scope not in ("both",direction):continue
        count=0
        for m in expr.finditer(normalized if kind=="literal" else text):
            if kind=="payment_card" and not luhn(m[0]):continue
            count+=1
            if reaction=="redact":spans.append(m.span())
        if count:
            matched.append({"rule":name,"kind":kind,"matches":count})
            if RANK[reaction]>RANK[decision]:decision=reaction
    out={"id":rid,"direction":direction,"action":decision,"signals":matched}
    if decision in ("review","refuse"):out["reason"]="configured_content_rule"
    elif emit:out["text"]=redact(text,spans)
    return out


def audit(raw,policy,emit=False):
    if len(raw)>MAX:raise ValueError("JSONL input exceeds 4 MiB.")
    lines=raw.split(b"\n",RECORDS+1)
    if lines and not lines[-1]:lines.pop()
    if not 1<=len(lines)<=RECORDS:raise ValueError("Expected 1–5,000 JSONL records.")
    policy_id,rules=compile_policy(policy)
    seen=set();results=[];size=0
    for j,b in enumerate(lines,1):
        try:
            r=inspect(parse(b,MAX_LINE),rules,emit)
            if r["id"] in seen:raise ValueError("Duplicate record ID.")
            seen.add(r["id"]);results.append(r)
            size+=len(json.dumps(r,ensure_ascii=True))
            if size>10*1024*1024:raise ValueError("Report exceeds 10 MiB; split the batch.")
        except (ValueError,RecursionError) as e:raise ValueError(f"Record {j}: {e}") from e
    return {"schema":"deepthan0ssnap.prompt-privacy.v1","policy":policy_id,"attribution":ATTR,
            "policy_sha256":sha256(policy).hexdigest(),
            "blocked":sum(r["action"] in ("review","refuse") for r in results),"records":results}


def load(path,n):
    with Path(path).open("rb") as f:return f.read(n+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy");p.add_argument("jsonl")
    p.add_argument("--emit-text",action="store_true",help="Emit accepted or redacted text; denied text remains suppressed.")
    cmd=p.parse_args()
    try:
        report=audit(load(cmd.jsonl,MAX),load(cmd.policy,512*1024),cmd.emit_text)
    except (OSError,ValueError,TypeError,RecursionError) as e:
        p.exit(2,"prompt-privacy: "+str(e)+"\n")
    print(json.dumps(report,sort_keys=True,ensure_ascii=True,indent=2))
    return int(bool(report["blocked"]))


if __name__=="__main__":
    sys.exit(main())
