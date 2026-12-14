"""Make a portable reading copy from a saved plain-text chat transcript."""
import argparse
from html import escape
import json
from pathlib import Path
import re
import sys
from unicodedata import category

CSS="""html{background:#f2f5fa;color:#15243b;font:16px/1.55 system-ui,sans-serif}
body{margin:0 auto;padding:1rem;max-width:52rem}h1{line-height:1.2}
.group{border-top:1px solid #8394ab;padding:0.8rem 0}
.turn{background:white;border-inline-start:.22rem solid #28538d;padding:.5rem .8rem;margin:.75rem 0}
.turn h3{margin:0 0 .2rem;font-size:1rem}.turn.user{border-color:#126b53}
.message{white-space:pre-wrap;overflow-wrap:anywhere;margin:0}
.summary{color:#364760}@media print{html{background:white}.turn{break-inside:avoid}}
"""


def strict(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def content(s,limit,single=False):
    if not isinstance(s,str) or not s.strip() or len(s)>limit:
        raise ValueError("expected nonempty bounded plain text")
    if any(category(c) in ("Cc","Cs","Cf") and (single or c not in "\n\r\t\u200c\u200d") for c in s):
        raise ValueError("unsupported control character in text")
    return s.replace("\r\n","\n").replace("\r","\n")


def rows(raw):
    if len(raw)>2*1024**2:
        raise ValueError("transcript exceeds 2 MiB")
    d=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=strict)
    if not isinstance(d,list) or not 2<=len(d)<=2000 or len(d)%2:
        raise ValueError("expected 1 to 1000 complete user–assistant exchanges")
    result=[]
    for i,m in enumerate(d,1):
        role="user" if i%2 else "assistant"
        if not isinstance(m,dict) or set(m)!={"role","content"} or m["role"]!=role:
            raise ValueError(f"message {i}: expected exact {role} role and content")
        result.append(content(m["content"],100000))
    return [(i//2+1,result[i],result[i+1]) for i in range(0,len(result),2)]


def choose(exchanges,omit):
    dropped=set()
    for spec in omit:
        if len(spec)>16 or not re.fullmatch(r"[0-9]+(?:-[0-9]+)?",spec):
            raise ValueError("omit values must look like 4 or 4-7")
        a,*rest=map(int,spec.split("-"))
        b=rest[0] if rest else a
        if not 1<=a<=b<=len(exchanges):
            raise ValueError("omission outside the original exchange range")
        dropped.update(range(a,b+1))
    selected=[(i,u,a) for i,u,a in exchanges if i not in dropped]
    if not selected:
        raise ValueError("select at least one exchange")
    return selected,len(dropped)


def create(raw,title,fmt,omit=()):
    title=content(title,120,single=True)
    selected,omitted=choose(rows(raw),omit)
    summary=f"{len(selected)} exchanges included; {omitted} omitted."
    if fmt=="text":
        out=[title,summary]
        for i,u,a in selected:
            out.extend((f"Exchange {i}",f"User:\n{u}",f"Assistant:\n{a}"))
        return "\n\n".join(out)+"\n"
    webpage=["<!doctype html>",'<html lang="en">',"<head>",'<meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width, initial-scale=1">',
             '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">',
             f"<title>{escape(title)}</title>",f"<style>{CSS}</style>",
             "</head>","<body>","<main>",f"<h1>{escape(title)}</h1>",f'<p class="summary">{summary}</p>']
    for i,u,a in selected:
        webpage.append(f'<section class="group" aria-labelledby="exchange-{i}"><h2 id="exchange-{i}">Exchange {i}</h2>')
        for role,msg in (("User",u),("Assistant",a)):
            webpage.extend((f'<article class="turn {role.lower()}"><h3>{role}</h3>',
                           f'<p class="message">{escape(msg)}</p>','</article>'))
        webpage.append("</section>")
    return "\n".join(webpage+["</main>","</body>","</html>",""])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("transcript",type=Path)
    p.add_argument("--title",default="Conversation")
    p.add_argument("--format",choices=("html","text"),default="html")
    p.add_argument("--omit",action="append",default=[],metavar="EXCHANGE_OR_RANGE")
    a=p.parse_args()
    try:
        with a.transcript.open("rb") as f:
            b=f.read(2*1024**2+1)
        sys.stdout.buffer.write(create(b,a.title,a.format,a.omit).encode("utf-8"))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"transcript error: {e}\n")


if __name__=="__main__":
    main()
