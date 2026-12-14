"""Review all drafted citations against separately pinned local source packets."""
import argparse,hashlib,html,json,re,sys
from pathlib import Path
from quotetrace import verify,loads
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\Z")
def name(k):return type(k) is str and KEY.fullmatch(k)
def fetch(root,f,limit):
    if not name(f):raise ValueError("use regular file basenames in the project directory")
    path=root/f
    if path.is_symlink() or not path.is_file():raise ValueError("citation component is not a regular file")
    with path.open("rb") as h:b=h.read(limit+1)
    if len(b)>limit:raise ValueError("citation component exceeds size limit")
    return b
def review(manifest):
    root=manifest.parent;raw=fetch(root,manifest.name,65536); d=loads(raw)
    if type(d) is not dict or set(d)!={"packets","claims","minimum_distinct_revisions","reject_captures_with_failures"}:
        raise ValueError("invalid citation workflow input")
    n,p,c,strict=(d[k] for k in ("minimum_distinct_revisions","packets","claims","reject_captures_with_failures"))
    if type(n) is not int or not 1<=n<=10 or type(p) is not list or not 1<=len(p)<=20 or type(c) is not list or not 1<=len(c)<=200 or type(strict) is not bool:
        raise ValueError("invalid citation workflow limits")
    refs={}; packets={}; size=0
    for packet in p:
        if type(packet) is not dict or set(packet)!={"id","packet","lock"} or not name(packet["id"]) or packet["id"] in packets:
            raise ValueError("duplicate or invalid packet ID")
        k=packet["id"]; b=fetch(root,packet["packet"],1024*1024);size+=len(b)
        if size>4*1024*1024:raise ValueError("source packet total exceeds 4 MiB")
        protected=fetch(root,packet["lock"],65536)
        result=verify(b,loads(protected))
        packet_ok=result["valid"] and (not strict or not result.get("capture_failures",0))
        packets[k]={"id":k,"usable":packet_ok,"packet_sha256":hashlib.sha256(b).hexdigest(),"lock_sha256":hashlib.sha256(protected).hexdigest(),"capture_failures":result.get("capture_failures"),"problem":result.get("reason") if not result["valid"] else ("capture_failures" if not packet_ok else None)}
        if packet_ok:
            for q in result["quotes"]:
                refs[(k,q["id"])]=q["revision_url"]
    seen=set();rows=[]
    for cl in c:
        if type(cl) is not dict or set(cl)!={"id","citations"} or not name(cl["id"]) or cl["id"] in seen or type(cl["citations"]) is not list or len(cl["citations"])>25:
            raise ValueError("invalid or repeated claim")
        seen.add(cl["id"]); good=[]; issues=[]; chosen=set()
        for a in cl["citations"]:
            if type(a) is not list or len(a)!=2 or not all(name(k) for k in a):raise ValueError("each citation needs packet and quote IDs")
            pair=tuple(a)
            if pair in chosen:
                issues.append({"ref":a,"reason":"duplicate_reference"});continue
            chosen.add(pair);u=refs.get(pair)
            if u:
                good.append({"ref":a,"revision_url":u})
            else:
                issues.append({"ref":a,"reason":"unverified_reference"})
        distinct=len({g["revision_url"] for g in good})
        if distinct<n:issues.append({"reason":"below_distinct_revision_requirement","required":n,"actual":distinct})
        rows.append({"id":cl["id"],"ready":not issues,"verified_sources":good,"issues":issues})
    return {"manifest_sha256":hashlib.sha256(raw).hexdigest(),"ready":all(p["usable"] for p in packets.values()) and all(c["ready"] for c in rows),"packets":list(packets.values()),"claims":rows}
def page(result):
    h=html.escape
    head="<!doctype html><html lang='en'><meta charset='utf-8'><title>CitationDesk review</title><h1>Citation review</h1>"
    p="<p>Ready for handoff: "+("Yes" if result["ready"] else "No")+"</p>"
    blocks=[]
    for c in result["claims"]:
        st="Verified references" if c["ready"] else "Review required"
        ul="".join("<li><a href='"+h(s["revision_url"],quote=True)+"'>"+h("/".join(s["ref"]))+"</a></li>" for s in c["verified_sources"])
        ul+="".join("<li>"+h(i["reason"])+"</li>" for i in c["issues"])
        blocks.append("<section><h2>"+h(c["id"])+"</h2><p>"+st+"</p><ul>"+ul+"</ul></section>")
    return head+p+"".join(blocks)+"</html>\n"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("manifest",type=Path);p.add_argument("--html",action="store_true");a=p.parse_args()
    try:r=review(a.manifest);sys.stdout.write(page(r) if a.html else json.dumps(r,indent=2)+"\n");return int(not r["ready"])
    except (OSError,ValueError,TypeError,RecursionError):
        print("invalid local citation packet or manifest",file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
