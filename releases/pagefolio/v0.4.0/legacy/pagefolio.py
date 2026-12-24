"""PageFolio: local searchable PDF evidence notebook."""
import argparse,html,json,re,sqlite3,subprocess
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True)
    commands=p.add_subparsers(dest="cmd",required=True)
    add=commands.add_parser("add");add.add_argument("pdf",type=Path);add.add_argument("--sha256",required=True);add.add_argument("--title",required=True)
    search=commands.add_parser("search");search.add_argument("phrase")
    note=commands.add_parser("note");note.add_argument("document");note.add_argument("page",type=int);note.add_argument("phrase");note.add_argument("text")
    commands.add_parser("list");export=commands.add_parser("export");export.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        with sqlite3.connect(a.db) as db:
            db.executescript("""CREATE TABLE IF NOT EXISTS docs(id TEXT PRIMARY KEY,title TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS pages(doc TEXT,n INTEGER,text TEXT,PRIMARY KEY(doc,n));
                CREATE TABLE IF NOT EXISTS notes(doc TEXT,page INTEGER,phrase TEXT,note TEXT,PRIMARY KEY(doc,page,phrase));""")
            if a.cmd=="add":
                with a.pdf.open("rb") as f:raw=f.read(8388609)
                if len(raw)>8388608 or not raw.startswith(b"%PDF-") or sha256(raw).hexdigest()!=a.sha256:raise ValueError("Invalid PDF or mismatched pin")
                if not 1<=len(a.title.strip())<=120:raise ValueError("Title length outside limit")
                out=subprocess.run(["pdftotext","-f","1","-l","100","-bbox","-","-"],input=raw,capture_output=True,timeout=20)
                if out.returncode or len(out.stdout)>4194304:raise ValueError("Local PDF parse failed or exceeded bounds")
                root=ET.fromstring(out.stdout);pages=root.findall(".//{*}page")
                if not pages:raise ValueError("No page geometry")
                texts=[" ".join("".join(w.itertext()) for w in page.findall(".//{*}word")) for page in pages]
                if not any(texts):raise ValueError("No embedded text; OCR not available")
                existing=db.execute("SELECT title FROM docs WHERE id=?",(a.sha256,)).fetchone()
                if existing and existing[0]!=a.title:raise ValueError("Same PDF already indexed under another title")
                db.execute("INSERT OR IGNORE INTO docs VALUES(?,?)",(a.sha256,a.title))
                db.executemany("INSERT OR IGNORE INTO pages VALUES(?,?,?)",[(a.sha256,i,t) for i,t in enumerate(texts,1)])
                result={"document":a.sha256,"indexed_pages":len(pages),"page_limit":100}
            elif a.cmd in ("search","note"):
                phrase=" ".join(a.phrase.split())
                if not 1<=len(phrase)<=160:raise ValueError("Phrase length outside limit")
                if a.cmd=="search":
                    rows=db.execute("SELECT doc,n,pages.text,title FROM pages JOIN docs ON doc=docs.id ORDER BY title,doc,n")
                    result=[]
                    for doc,page,text,title in rows:
                        match=re.search(re.escape(phrase),text,re.IGNORECASE)
                        if match:result.append({"document":doc,"title":title,"page":page,"excerpt":text[max(0,match.start()-45):match.end()+45]})
                else:
                    page=db.execute("SELECT text FROM pages WHERE doc=? AND n=?",(a.document,a.page)).fetchone()
                    if not page or not re.search(re.escape(phrase),page[0],re.IGNORECASE):raise ValueError("Phrase is absent from selected indexed page")
                    if not 1<=len(a.text.strip())<=2000:raise ValueError("Note length outside limit")
                    db.execute("INSERT INTO notes VALUES(?,?,?,?) ON CONFLICT(doc,page,phrase) DO UPDATE SET note=excluded.note",(a.document,a.page,phrase,a.text))
                    result={"saved":True,"page":a.page}
            else:
                rows=[dict(zip(("document","title","page","phrase","note"),x)) for x in db.execute("SELECT doc,title,page,phrase,note FROM notes JOIN docs ON notes.doc=docs.id ORDER BY title,doc,page,phrase")]
                if a.cmd=="list":result=rows
                else:
                    esc=lambda v:html.escape(str(v),quote=True)
                    body="".join(f'<article><h2>{esc(r["title"])} · page {r["page"]}</h2><p>{esc(r["phrase"])}</p><pre>{esc(r["note"])}</pre><p>PDF SHA-256: <code>{esc(r["document"])}</code></p></article>' for r in rows)
                    with a.output.open("x",encoding="utf-8") as f:f.write('<!doctype html><html lang="en"><meta charset="utf-8"><title>PageFolio evidence</title><main><h1>PageFolio evidence</h1>'+body+'</main></html>')
                    result={"exported":len(rows)}
        print(json.dumps(result))
    except (ValueError,OSError,sqlite3.Error,subprocess.TimeoutExpired,ET.ParseError) as err:p.exit(2,f"PageFolio held: {err}\n")
if __name__=="__main__":main()
