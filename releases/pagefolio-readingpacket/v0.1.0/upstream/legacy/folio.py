"""PageFolio offline document library and local review app."""
import argparse,csv,html,io,json,re,secrets,sqlite3,subprocess
from office import extract as parse_office
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from http.server import HTTPServer,BaseHTTPRequestHandler
from urllib.parse import parse_qs,urlsplit
from xml.etree import ElementTree as ET
from PIL import Image

LIMIT=8388608
def run(args,data=None):
    p=subprocess.run(args,input=data,capture_output=True,timeout=30)
    if p.returncode or len(p.stdout)>20*1024*1024:raise ValueError("Native parser failed or exceeded bounds")
    return p.stdout
def connect(db):
    c=sqlite3.connect(db);c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""CREATE TABLE IF NOT EXISTS library(id TEXT PRIMARY KEY,title TEXT,kind TEXT);
    CREATE TABLE IF NOT EXISTS content(doc TEXT,page INTEGER,method TEXT,words TEXT,PRIMARY KEY(doc,page),FOREIGN KEY(doc) REFERENCES library(id));
    CREATE TABLE IF NOT EXISTS annotations(id INTEGER PRIMARY KEY,doc TEXT,page INTEGER,start INTEGER,end INTEGER,note TEXT,FOREIGN KEY(doc,page) REFERENCES content(doc,page));""")
    return c
def ocr(png):
    with Image.open(io.BytesIO(png)) as im:w,h=im.size
    out=run(["tesseract","stdin","stdout","-l","eng","--psm","6","tsv"],png)
    rows=[]
    for x in csv.DictReader(io.StringIO(out.decode()),delimiter="\t"):
        if x["level"]!="5" or not x["text"].strip():continue
        l,t,bw,bh=map(int,(x["left"],x["top"],x["width"],x["height"]))
        rows.append({"text":x["text"],"box":[l/w,t/h,(l+bw)/w,(t+bh)/h],"confidence":float(x["conf"]),"channel":"ocr"})
    return rows
def parse(path,pin):
    with path.open("rb") as f:raw=f.read(LIMIT+1)
    if not raw or len(raw)>LIMIT or sha256(raw).hexdigest()!=pin:raise ValueError("Input too large or wrong exact SHA-256")
    if raw.startswith(b"PK\x03\x04"):return parse_office(raw)
    if raw.startswith(b"%PDF-"):
        info=run(["pdfinfo","-"],raw).decode()
        hit=re.search(r"^Pages:\s+(\d+)",info,re.M)
        if not hit or not 1<=int(hit[1])<=20:raise ValueError("PDF must contain 1–20 pages")
        n=int(hit[1]);root=ET.fromstring(run(["pdftotext","-bbox","-","-"],raw))
        pages=root.findall(".//{*}page")
        if len(pages)!=n:raise ValueError("Native page count mismatch")
        result=[]
        for i,page in enumerate(pages,1):
            w,h=float(page.attrib["width"]),float(page.attrib["height"])
            words=[{"text":"".join(x.itertext()),"box":[float(x.attrib[k])/d for k,d in zip(("xMin","yMin","xMax","yMax"),(w,h,w,h))],"confidence":None,"channel":"embedded"} for x in page.findall(".//{*}word")]
            png=run(["pdftoppm","-f",str(i),"-l",str(i),"-scale-to","1800","-singlefile","-png","-"],raw)
            native=ocr(png)
            if words:
                # Keep separate OCR and embedded evidence; do not manufacture inferred alignment or overwrite embedded text.
                result.append(("mixed",words+native))
            else:result.append(("ocr",native))
        return "pdf",result
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("PNG","JPEG") or getattr(im,"n_frames",1)!=1 or max(im.size)>4000:raise ValueError("Use a bounded single PNG/JPEG")
        b=io.BytesIO();im.convert("RGB").save(b,format="PNG")
    return "image",[("ocr",ocr(b.getvalue()))]
def ingest(db,path,pin,title):
    if not 1<=len(title.strip())<=120:raise ValueError("Invalid title")
    kind,pages=parse(Path(path),pin)
    if not any(w for _,w in pages):raise ValueError("No text detected")
    with connect(db) as c:
        if c.execute("SELECT 1 FROM library WHERE id=?",(pin,)).fetchone():raise ValueError("Document already indexed")
        c.execute("INSERT INTO library VALUES(?,?,?)",(pin,title,kind))
        c.executemany("INSERT INTO content VALUES(?,?,?,?)",[(pin,i,m,json.dumps(w)) for i,(m,w) in enumerate(pages,1)])
    return {"document":pin,"pages":len(pages),"methods":[m for m,_ in pages]}
def pages(db):
    with connect(db) as c:return c.execute("SELECT doc,page,method,words,title FROM content JOIN library ON doc=id ORDER BY title,doc,page").fetchall()
def search(db,query):
    terms=query.casefold().split()
    if not terms or len(query)>160:raise ValueError("Enter a short phrase")
    result=[]
    for doc,page,method,raw,title in pages(db):
        words=json.loads(raw)
        for i in range(len(words)):
            segment=words[i:i+len(terms)]
            if ([x["text"].casefold() for x in segment]==terms and
                len({(x.get("channel"),x.get("shape"),x.get("paragraph")) for x in segment})==1):
                result.append({"doc":doc,"title":title,"page":page,"method":method,"start":i,"end":i+len(terms),"words":segment})
    return result
def addnote(db,doc,page,start,end,note):
    if not 1<=len(note.strip())<=2000:raise ValueError("Note required")
    with connect(db) as c:
        row=c.execute("SELECT words FROM content WHERE doc=? AND page=?",(doc,page)).fetchone()
        if not row or not 0<=start<end<=len(json.loads(row[0])):raise ValueError("Invalid selected word region")
        c.execute("INSERT INTO annotations(doc,page,start,end,note) VALUES(?,?,?,?,?)",(doc,page,start,end,note))
def answer(db,query):
    hits=search(db,query)
    return {"status":"exact-extractive" if hits else "unsupported","question_phrase":query,
            "answers":[{"doc":r["doc"],"section":r["page"],"title":r["title"],"method":r["method"],
                        "text":" ".join(w["text"] for w in r["words"]),"regions":[w["box"] for w in r["words"]]} for r in hits[:50]],
            "scope":"Exact phrase only; no synthesis or arbitrary question answering"}
def notes(db):
    with connect(db) as c:
        rows=c.execute("SELECT a.doc,a.page,a.start,a.end,a.note,p.words,p.method,l.title FROM annotations a JOIN content p ON a.doc=p.doc AND a.page=p.page JOIN library l ON a.doc=l.id ORDER BY a.id").fetchall()
    return [{"doc":d,"page":p,"method":m,"title":t,"note":n,"words":json.loads(w)[s:e]} for d,p,s,e,n,w,m,t in rows]
def render(db,token,query="",message=""):
    esc=lambda s:html.escape(str(s),quote=True)
    h=['<!doctype html><meta charset=utf-8><title>PageFolio</title><style>body{font:16px system-ui;max-width:900px;margin:auto;padding:1em}article{border:1px solid #aaa;padding:1em;margin:1em 0}input,textarea,button{font:inherit;margin:.3em}</style><h1>PageFolio local library</h1>',f'<p>{esc(message)}</p>']
    h.append(f'<form method=post action=/import><input type=hidden name=token value="{token}"><label>Local trusted path <input name=path required></label><label>SHA-256 <input name=pin required></label><label>Title <input name=title required></label><button>Import PDF, image, DOCX or PPTX</button></form>')
    h.append('<h2>Library</h2><ul>'+''.join(f'<li>{esc(t)} · section {p} ({esc(m)})</li>' for _,p,m,_,t in pages(db))+'</ul>')
    h.append(f'<form><label>Exact words <input name=q value="{esc(query)}"></label><button>Search</button></form>')
    if query:
        for r in search(db,query):
            h.append(f'<article>{esc(r["title"])} · section {r["page"]} · {esc(r["method"])}<p>{esc(" ".join(w["text"] for w in r["words"]))}</p><p>Normalized region: {esc([w["box"] for w in r["words"]])}</p><form method=post action=/note>')
            for k,v in dict(token=token,doc=r["doc"],page=r["page"],start=r["start"],end=r["end"]).items():h.append(f'<input type=hidden name={k} value="{esc(v)}">')
            h.append('<label>Review note <textarea name=note required></textarea></label><button>Save note</button></form></article>')
    h.append('<form action=/answer><label>Find evidence for an exact phrase <input name=q required></label><button>Find exact answer</button></form>')
    h.append('<h2>Saved review</h2>'+''.join(f'<article>{esc(x["title"])} · section {x["page"]}<p>{esc(x["note"])}</p></article>' for x in notes(db)))
    h.append('<a href="/export.json">Download JSON review</a> · <a href="/export.csv">Download CSV review</a>')
    return "".join(h)
def serve(db,port):
    token=secrets.token_hex(24)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def reply(self,code,body,kind="text/html; charset=utf-8",download=None):
            b=body.encode();self.send_response(code);self.send_header("Content-Type",kind);self.send_header("Content-Length",str(len(b)))
            self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'")
            if download:self.send_header("Content-Disposition",f'attachment; filename="{download}"')
            self.end_headers();self.wfile.write(b)
        def local(self):return self.headers.get("Host")==f"127.0.0.1:{self.server.server_port}"
        def do_GET(self):
            if not self.local():self.reply(403,"Local host required");return
            try:
                u=urlsplit(self.path)
                if u.path=="/answer":self.reply(200,json.dumps(answer(db,parse_qs(u.query).get("q",[""])[0])),"application/json")
                elif u.path=="/export.json":self.reply(200,json.dumps(notes(db)),"application/json","review.json")
                elif u.path=="/export.csv":
                    s=io.StringIO();w=csv.writer(s);w.writerow(["document","page","method","title","note","words"])
                    def safe(v):
                        v=str(v);return "'"+v if v.lstrip().startswith(("=","+","-","@")) else v
                    for n in notes(db):w.writerow([safe(n[k]) for k in ("doc","page","method","title","note")]+[safe(" ".join(x["text"] for x in n["words"]))])
                    self.reply(200,s.getvalue(),"text/csv","review.csv")
                elif u.path=="/":self.reply(200,render(db,token,parse_qs(u.query).get("q",[""])[0]))
                else:self.reply(404,"Not found")
            except Exception:self.reply(400,"Request held")
        def do_POST(self):
            if not self.local():self.reply(403,"Local host required");return
            try:
                n=int(self.headers["Content-Length"])
                if not 0<n<=16384:raise ValueError()
                data={k:v[0] for k,v in parse_qs(self.rfile.read(n).decode()).items()}
                if data.pop("token",None)!=token:raise ValueError()
                if self.path=="/import":ingest(db,data["path"],data["pin"],data["title"])
                elif self.path=="/note":addnote(db,data["doc"],int(data["page"]),int(data["start"]),int(data["end"]),data["note"])
                else:raise ValueError()
                self.reply(200,render(db,token,message="Saved."))
            except Exception:self.reply(400,"Request held")
    with HTTPServer(("127.0.0.1",port),Handler) as server:
        print(json.dumps({"port":server.server_port}),flush=True);server.serve_forever()
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);p.add_argument("--port",type=int,default=0)
    a=p.parse_args();serve(a.db,a.port)
