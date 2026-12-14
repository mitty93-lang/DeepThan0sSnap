"""SourceSift: attributed text and image discovery through Wikimedia APIs."""
import argparse
import csv
from datetime import datetime,timezone
from html.parser import HTMLParser
import io
import json
import re
import sys
from urllib.error import URLError
from urllib.parse import quote,urlencode,urlsplit,urlunsplit
from urllib.request import Request,HTTPRedirectHandler,build_opener

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
UA="DeepThan0sSnap-SourceSift/0.1 (https://github.com/mitty93-lang/DeepThan0sSnap)"
WIKI="https://en.wikipedia.org/w/rest.php/v1/search/page"
COMMONS="https://commons.wikimedia.org/w/api.php"
MEDIA={"image/jpeg","image/png","image/gif","image/webp"}
CAP=2*1024*1024


def https(url,hosts):
    if not isinstance(url,str) or len(url)>1800 or any(c.isspace() for c in url):
        return False
    try:
        p=urlsplit(url)
        return (p.scheme=="https" and p.hostname in hosts and p.username is None and p.password is None
                and p.port in (None,443))
    except ValueError:return False


class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not https(newurl,{urlsplit(req.full_url).hostname}):
            raise ValueError("Search service redirected outside its approved origin.")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def remote(url):
    if not https(url,{"en.wikipedia.org","commons.wikimedia.org"}):
        raise ValueError("Search endpoint outside supported service.")
    with build_opener(Redirect()).open(Request(url,headers={"User-Agent":UA,"Accept":"application/json"}),timeout=8) as res:
        if res.headers.get_content_type()!="application/json":
            raise ValueError("Search service did not return JSON.")
        raw=res.read(CAP+1)
    if len(raw)>CAP:raise ValueError("Search response exceeds 2 MiB.")
    return json.loads(raw)


class Clean(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.skip=0;self.fields=[]
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):self.skip+=1
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.skip:self.skip-=1
    def handle_data(self,text):
        if not self.skip:self.fields.append(text)


def clean(text):
    if not isinstance(text,str):return ""
    parser=Clean();parser.feed(text[:8192]);parser.close()
    joined="".join(parser.fields)
    return " ".join("".join(c if c.isprintable() else " " for c in joined).split())[:500]


def web(d):
    if not isinstance(d,dict) or not isinstance(d.get("pages"),list):
        raise ValueError("Invalid Wikipedia response.")
    seen=set();out=[]
    for x in d["pages"]:
        if not isinstance(x,dict):continue
        key=x.get("key");title=clean(x.get("title"))
        if not isinstance(key,str) or not key or not title or key in seen:continue
        seen.add(key)
        out.append({"kind":"web","title":title,"url":"https://en.wikipedia.org/wiki/"+quote(key,safe=""),
                    "description":clean(x.get("description")),"source":"English Wikipedia",
                    "license_note":"Check the article for attribution, licensing and exceptions."})
    return out


def cc_url(u):
    if not isinstance(u,str):return None
    if u.startswith("http://creativecommons.org/"):u="https"+u[4:]
    if not https(u,{"creativecommons.org"}):return None
    p=urlsplit(u)
    if p.query or p.fragment:return None
    path=p.path
    if re.fullmatch(r"/licenses/(?:by|by-sa)/(?:1\.0|2\.0|2\.5|3\.0|4\.0)(?:/[a-z]{2,12})?/?",path):
        return u,True
    if path.rstrip("/") in ("/publicdomain/zero/1.0","/publicdomain/mark/1.0"):
        return u,False
    return None


def images(d):
    if not isinstance(d,dict) or "error" in d or "query" not in d and "batchcomplete" not in d:
        raise ValueError("Invalid Commons response.")
    pages=d.get("query",{}).get("pages",{})
    if not isinstance(pages,dict):raise ValueError("Invalid Commons page map.")
    seen=set();out=[]
    def rank(item):
        if not isinstance(item,dict):return 10**9
        value=item.get("index")
        return value if type(value) is int else 10**9
    for x in sorted(pages.values(),key=rank):
        if not isinstance(x,dict):continue
        vals=x.get("imageinfo")
        if not isinstance(vals,list) or not vals or not isinstance(vals[0],dict):continue
        m=vals[0];meta=m.get("extmetadata")
        if not isinstance(meta,dict):continue
        def field(n):
            val=meta.get(n)
            return val.get("value") if isinstance(val,dict) else None
        license=cc_url(field("LicenseUrl"))
        artist=clean(field("Artist"));label=clean(field("LicenseShortName"))
        page=m.get("descriptionurl");asset=m.get("url")
        if (not license or license[1] and not artist or m.get("mime") not in MEDIA or
            not https(page,{"commons.wikimedia.org"}) or not https(asset,{"upload.wikimedia.org"}) or page in seen):
            continue
        seen.add(page)
        clean_asset=urlunsplit(urlsplit(asset)._replace(query="",fragment=""))
        out.append({"kind":"image","title":clean(x.get("title")),"url":page,"asset_url":clean_asset,"attribution":artist,
                    "license":label,"license_url":license[0],"source":"Wikimedia Commons"})
    return out


def plan(query,limit,surface,fetch=remote):
    if (not isinstance(query,str) or not 2<=len(query.strip())<=160 or any(not c.isprintable() for c in query) or
            type(limit) is not int or not 1<=limit<=20):
        raise ValueError("Search terms must be 2–160 printable characters and limit 1–20.")
    q=query.strip();out=[];checks={}
    jobs=[]
    if surface in ("web","both"):jobs.append(("web",WIKI+"?"+urlencode({"q":q,"limit":limit}),web))
    if surface in ("image","both"):
        args={"action":"query","format":"json","generator":"search","gsrnamespace":6,
              "gsrsearch":q,"gsrlimit":min(40,limit*2),"prop":"imageinfo","iiprop":"url|mime|extmetadata",
              "iiextmetadatafilter":"Artist|LicenseShortName|LicenseUrl"}
        jobs.append(("image",COMMONS+"?"+urlencode(args),images))
    if not jobs:raise ValueError("Unknown search surface.")
    for name,url,parse in jobs:
        try:
            rows=parse(fetch(url))[:limit];out.extend(rows);checks[name]={"status":"ok","matches":len(rows)}
        except (URLError,ValueError,TimeoutError,TypeError,AttributeError,RecursionError):
            checks[name]={"status":"unavailable","matches":0}
    return {"attribution":ATTR,"query":q,"checked_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "surfaces":checks,"results":out}


def spreadsheet(text):
    if text.lstrip().startswith(("=","+","-","@")):return "'"+text
    return text


def dump_csv(obj):
    out=io.StringIO(newline="")
    fields=("kind","title","url","asset_url","source","attribution","license","license_url","description","license_note")
    w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
    w.writeheader()
    for row in obj["results"]:w.writerow({k:spreadsheet(v) for k,v in row.items()})
    return out.getvalue()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("query");p.add_argument("--surface",choices=["web","image","both"],default="both")
    p.add_argument("--limit",type=int,default=5);p.add_argument("--format",choices=["json","csv"],default="json")
    a=p.parse_args()
    try:r=plan(a.query,a.limit,a.surface)
    except ValueError as e:p.exit(2,"source-sift: "+str(e)+"\n")
    failed=[name for name,x in r["surfaces"].items() if x["status"]!="ok"]
    if a.format=="csv":
        print(dump_csv(r),end="")
        if failed:print("Unavailable sources: "+", ".join(failed),file=sys.stderr)
    else:print(json.dumps(r,indent=2,ensure_ascii=True,sort_keys=True))
    return int(bool(failed))


if __name__=="__main__":
    raise SystemExit(main())
