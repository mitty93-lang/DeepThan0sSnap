"""Local text-only chapter reading transcript from caller-pinned authorized WebVTT."""
import argparse,hashlib,html,io,json,re,sys,zipfile,unicodedata
from pathlib import Path
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="deepthan0ssnap.chaptertranscript.v1"
LIMIT=8*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2,allow_nan=False)+"\n").encode()
def need(x,m):
    if not x:raise ValueError(m)
def fields(x,s):need(type(x)is dict and set(x)==set(s.split()),"unexpected fields")
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d,"duplicate field");d[k]=v
    return d
def read(p,n):
    p=Path(p);need(not p.is_symlink()and p.is_file(),"regular local file required")
    with p.open("rb")as f:b=f.read(n+1)
    need(len(b)<=n,"file too large");return b
def pin(x):return type(x)is str and re.fullmatch("[a-f0-9]{64}",x)is not None
def label(x):return type(x)is str and 1<=len(x)<=100 and x==x.strip() and x.isprintable() and not any(unicodedata.category(c) in ("Cc","Cs","Cf")for c in x)
def ident(x):return type(x)is str and re.fullmatch("[a-z][a-z0-9-]{0,31}",x)is not None
def start():
    p=Path(__file__).resolve().parent/"upstream"
    for name,prefix,expected in (
        ("captionparser",b'import re,html,unicodedata\nfrom . import captiondelivery\nMAX_TIME=360000000\n',"e07cb21b0a228fe1812a105b91656df3e1db289617c41a0266595cf86ad8a793"),
        ("captiondelivery",b'import re\n',"83ccd4fab5f701df35299e842621fc9d1efbf7e37a0d7a1e97d920afbd5ccc95")):
        file=read(p/(name+".py"),8000)
        excerpt=read(p/("review-parser.py.txt"if name=="captionparser"else"delivery-timing.py.txt"),8000)
        need(sha(file)==expected and file==prefix+excerpt,"native parser source mismatch")
    from upstream.captionparser import parse_vtt
    return parse_vtt
def parse_plan(raw,n):
    need(len(raw)<=65536,"plan too large")
    x=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(x,"schema title source_sha256 chapters omitted")
    need(x["schema"]==SCHEMA and label(x["title"]) and pin(x["source_sha256"]),"invalid plan")
    cs=x["chapters"];omit=x["omitted"]
    need(type(cs)is list and 1<=len(cs)<=32 and type(omit)is list and len(omit)<=n,"chapter/omission limit")
    seen=set();used=set();last=0
    for c in cs:
        fields(c,"id title first last");a,b=c["first"],c["last"]
        need(ident(c["id"])and c["id"]not in seen and label(c["title"])and type(a)is int and type(b)is int and last<a<=b<=n,"invalid/overlapping chapter range")
        seen.add(c["id"]);used.update(range(a,b+1));last=b
    need(all(type(i)is int and 1<=i<=n for i in omit) and len(set(omit))==len(omit) and not used.intersection(omit)and used|set(omit)==set(range(1,n+1)),"every cue must be explicitly included or omitted once")
    return x
def stamp(ms):
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02}.{ms:03}"
def inspect(raw,planraw):
    need(len(raw)<=2*1024*1024,"caption size bound")
    parsed=start()(raw);x=parse_plan(planraw,len(parsed));need(sha(raw)==x["source_sha256"],"source caption pin mismatch")
    prev=0
    for c in parsed:
        need(c["start_ms"]>=prev,"captions overlap or out of order; revise source before organization")
        prev=c["end_ms"]
    sections=[]
    for c in x["chapters"]:
        rows=parsed[c["first"]-1:c["last"]]
        sections.append(dict(id=c["id"],title=c["title"],first=c["first"],last=c["last"],start_ms=rows[0]["start_ms"],end_ms=rows[-1]["end_ms"],cues=rows))
    r=dict(schema=SCHEMA+".report",credit=CREDIT,title=x["title"],source_sha256=sha(raw),plan_sha256=sha(planraw),source_cues=len(parsed),selected_cues=sum(len(s["cues"])for s in sections),omitted_cues=sorted(x["omitted"]),chapters=sections)
    r["review_pin"]=sha(enc(r));return r
def render(r):
    esc=lambda s:html.escape(s,quote=True)
    name=esc(r["title"])
    nav="".join(f'<li><a href="#chapter-{s["id"]}">{esc(s["title"])}</a></li>'for s in r["chapters"])
    htm=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'none\'; form-action \'none\'; base-uri \'none\'"><title>'+name+'</title></head><body><main><h1>'+name+'</h1><p>Text-only reading transcript; times are source caption labels.</p><nav aria-label="Chapters"><ol>'+nav+'</ol></nav>']
    txt=[r["title"],CREDIT,"Text-only reading transcript. Times are source caption labels.",""]
    for s in r["chapters"]:
        htm.append(f'<section aria-labelledby="chapter-{s["id"]}"><h2 id="chapter-{s["id"]}">{esc(s["title"])}</h2><p>{stamp(s["start_ms"])} – {stamp(s["end_ms"])}</p>')
        txt.extend([s["title"],stamp(s["start_ms"])+" – "+stamp(s["end_ms"])])
        for c in s["cues"]:
            t=stamp(c["start_ms"])+" – "+stamp(c["end_ms"]);id=c["id"]
            htm.append(f'<article id="{id}"><p>{t}</p><p>'+ "<br>".join(esc(z)for z in c["lines"])+"</p></article>")
            txt.extend([id+" "+t,*c["lines"],""])
        htm.append("</section>")
    htm.append("</main><footer>"+esc(CREDIT)+"</footer></body></html>\n")
    return "".join(htm).encode(),("\n".join(txt)+"\n").encode()
def bundle(raw,planraw,review_pin):
    r=inspect(raw,planraw);need(pin(review_pin)and review_pin==r["review_pin"],"review pin mismatch")
    h,t=render(r);files={"plan.json":planraw,"chapter-map.json":enc(r),"reading.html":h,"transcript.txt":t,"receipt.json":enc(dict(schema=SCHEMA+".receipt",credit=CREDIT,source_sha256=sha(raw),plan_sha256=sha(planraw),review_pin=review_pin,reading_sha256=sha(h),transcript_sha256=sha(t)))}
    files["SHA256SUMS"]="".join(sha(v)+"  "+k+"\n"for k,v in sorted(files.items())).encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w")as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    b=out.getvalue();need(len(b)<=LIMIT,"output exceeds shared archive bound");return b
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True);a=s.add_parser("inspect");a.add_argument("vtt");a.add_argument("plan")
    for k in("export","verify"):
        a=s.add_parser(k);a.add_argument("vtt");a.add_argument("plan");a.add_argument("review_pin");a.add_argument("archive",type=Path)
    q=p.parse_args()
    try:
        raw=read(q.vtt,2*1024*1024);plan=read(q.plan,65536)
        if q.cmd=="inspect":print(enc(inspect(raw,plan)).decode(),end="");return 0
        b=bundle(raw,plan,q.review_pin)
        if q.cmd=="export":
            need(q.archive.suffix.lower()==".zip","ZIP required")
            with q.archive.open("xb")as f:f.write(b)
        else:need(read(q.archive,LIMIT)==b,"exact archive replay mismatch")
        print(sha(b));return 0
    except(ValueError,TypeError,KeyError,OSError,ArithmeticError,RecursionError)as e:print("ChapterTranscript:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
