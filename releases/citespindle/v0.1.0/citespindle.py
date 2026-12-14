"""CiteSpindle bounded Wikipedia search and revision reading. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit,unquote,quote,urlencode
from urllib.request import build_opener,HTTPRedirectHandler,Request

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
HOST="https://en.wikipedia.org"
REST=HOST+"/w/rest.php/v1/"
AGENT="DeepThan0sSnap-CiteSpindle/0.1 (https://github.com/mitty93-lang/DeepThan0sSnap)"
MAX=1_500_000


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*a,**k):
        return None


OPENER=build_opener(NoRedirect())


def title(value):
    if not isinstance(value,str):
        raise ValueError("Expected article title")
    u=unquote(value,encoding="utf-8",errors="strict").replace(" ","_")
    if (not u or len(u)>180 or len(u.encode())>300 or any(c in u for c in (":","#","?","/","\\","%")) or
            u in (".","..") or any(ord(c)<32 or ord(c)==127 for c in u)):
        raise ValueError("Expected an encyclopedia title, not a special page")
    return u


def url_title(value):
    u=urlsplit(value)
    if u.scheme!="https" or u.netloc!="en.wikipedia.org" or not u.path.startswith("/wiki/") or u.query or u.fragment:
        raise ValueError("Use a direct https://en.wikipedia.org/wiki/ article URL")
    return title(u.path[6:])


def fetch(endpoint,kind):
    req=Request(REST+endpoint,headers={"User-Agent":AGENT,"Accept":kind})
    for trial in range(2):
        try:
            with OPENER.open(req,timeout=12) as response:
                if response.headers.get_content_type()!=kind:
                    raise ValueError("Unexpected Wikimedia response type")
                raw=response.read(MAX+1)
            if len(raw)>MAX:
                raise ValueError("Article response exceeds 1.5 MB")
            return raw.decode("utf-8")
        except HTTPError as e:
            if e.code not in {502,503,504} or trial:
                raise
        except OSError:
            if trial:
                raise
        time.sleep(.35)


def get_json(path):
    return json.loads(fetch(path,"application/json"))


VOID={"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
IGNORED={"script","style","head","table","math","sup","figure","audio","video","form","button","nav","aside","noscript"}
INSET={"hatnote","shortdescription","metadata","mw-editsection","mw-ref","reference","navbox","sidebar"}


class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.paragraph=None;self.current=[]
        self.paragraphs=[];self.links=[]

    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_starttag(self,tag,attrs):
        parent_ignored=self.stack[-1][1] if self.stack else False
        d=dict(attrs)
        hidden=parent_ignored or tag in IGNORED or bool(INSET.intersection((d.get("class") or "").split()))
        if tag not in VOID:
            self.stack.append((tag,hidden))
            if len(self.stack)>192:
                raise ValueError("Too many nested HTML elements")
        if tag=="p" and not hidden and len(self.paragraphs)<4:
            self.paragraph=len(self.stack);self.current=[]
        if tag=="a" and not hidden and self.paragraph is not None and len(self.links)<45:
            href=d.get("href") or ""
            try:
                link=(title(href[2:]) if href.startswith("./") else
                      title(href[6:]) if href.startswith("/wiki/") else None)
                if link and link not in self.links:
                    self.links.append(link)
            except ValueError:
                pass

    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                if self.paragraph is not None and i<self.paragraph:
                    s=" ".join("".join(self.current).split()).strip()
                    if len(s)>20:
                        self.paragraphs.append(s)
                    self.paragraph=None
                del self.stack[i:]
                return

    def handle_data(self,s):
        if self.paragraph is not None and self.stack and not self.stack[-1][1]:
            self.current.append(s)


def bounded_plan(obj):
    if not isinstance(obj,dict) or set(obj)-{"queries","urls","follow_terms","max_pages","results_per_query","excerpt_chars"}:
        raise ValueError("Unknown plan field")
    q=obj.get("queries",[]);urls=obj.get("urls",[]);terms=obj.get("follow_terms",[])
    for v,cap,n in [(q,3,120),(urls,3,300),(terms,5,45)]:
        if not isinstance(v,list) or len(v)>cap or any(not isinstance(s,str) or not 1<=len(s.strip())<=n for s in v):
            raise ValueError("Invalid query, article URL or follow-up list")
    if not (q or urls):
        raise ValueError("Include at least one query or article URL")
    numbers=[obj.get("max_pages",5),obj.get("results_per_query",2),obj.get("excerpt_chars",150)]
    for i,(lo,hi) in enumerate(((1,8),(1,3),(60,240))):
        if type(numbers[i]) is not int or not lo<=numbers[i]<=hi:
            raise ValueError("Invalid page, search or excerpt limit")
    return [s.strip() for s in q],[url_title(s) for s in urls],[s.casefold().strip() for s in terms],*numbers


def read_article(key,length):
    obj=get_json("page/"+quote(title(key),safe="")+"/bare")
    rev=obj["latest"]["id"]
    if type(rev) is not int or rev<=0:
        raise ValueError("Invalid article revision")
    key=title(obj["key"])
    if not str(obj["license"]["url"]).startswith("https://creativecommons.org/licenses/by-sa/"):
        raise ValueError("Article has no recognized attribution metadata")
    d=Extract()
    d.feed(fetch(f"revision/{rev}/html","text/html"));d.close()
    if not d.paragraphs:
        raise ValueError("No readable article paragraph")
    prose=" ".join(d.paragraphs)
    if len(prose)>length:
        prose=prose[:length].rsplit(" ",1)[0]+"…"
    return {"title":obj["title"],"key":key,"source":f"{HOST}/wiki/{quote(key,safe='')}",
            "revision":rev,"revision_url":f"{HOST}/w/index.php?oldid={rev}",
            "revision_timestamp":obj["latest"]["timestamp"],"license":obj["license"]["url"],
            "excerpt":prose,"credit":"English Wikipedia contributors"},d.links


def research(plan):
    qs,urls,terms,cap,per,n=bounded_plan(plan)
    pending=[(k,"direct_url",None) for k in urls];done=set();written=set();failures=[];sources=[];searches=[]
    for q in qs:
        try:
            resp=get_json("search/page?"+urlencode({"q":q,"limit":per}))
            keys=[]
            for p in resp["pages"][:per]:
                try:keys.append(title(p["key"]))
                except ValueError:continue
            searches.append({"query":q,"matches":keys})
            pending.extend((k,"search",None) for k in keys)
        except (OSError,ValueError,KeyError,TypeError):
            failures.append({"stage":"search","query":q})
    linked=[]
    while (pending or linked) and len(done)<cap:
        key,stage,parent=(pending or linked).pop(0)
        key=title(key)
        if key.casefold() in done:
            continue
        done.add(key.casefold())
        try:
            item,links=read_article(key,n)
        except (OSError,ValueError,KeyError,TypeError):
            failures.append({"stage":stage,"article":key});continue
        if item["revision"] in written:
            continue
        written.add(item["revision"])
        sources.append(item|{"stage":stage,"from_revision":parent})
        if stage!="follow_up":
            for candidate in links:
                if any(t in candidate.replace("_"," ").casefold() for t in terms):
                    linked.append((candidate,"follow_up",item["revision"]))
    return {"schema":"deepthan0ssnap.citespindle.v1","attribution":ATTR,
            "searches":searches,"sources":sources,"failures":failures,"pages_attempted":len(done)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path)
    a=p.parse_args(argv)
    try:
        with a.plan.open("rb") as f:
            raw=f.read(16385)
        if len(raw)>16384:
            raise ValueError("Plan exceeds 16 KiB")
        result=research(json.loads(raw))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"citespindle: {e}\n")
    print(json.dumps(result,indent=2,ensure_ascii=False))
    return 1 if result["failures"] or not result["sources"] else 0


if __name__=="__main__":
    sys.exit(main())
