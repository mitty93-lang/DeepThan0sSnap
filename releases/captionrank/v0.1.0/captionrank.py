"""Rank locally supplied image-library text metadata without opening image files."""
import argparse, hashlib, json, re, sqlite3, sys
from pathlib import Path

KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,95}\Z")
TOKEN=re.compile(r"[^\W_]+",re.UNICODE)

def query(raw, words, limit):
    if len(raw)>4*1024*1024 or len(words)>256:
        raise ValueError("input exceeds limits")
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("limit must be 1 through 100")
    terms=list(dict.fromkeys(t.casefold() for t in TOKEN.findall(words)))
    if not 1<=len(terms)<=16:
        raise ValueError("query needs 1 through 16 terms")
    docs=json.loads(raw)
    if type(docs) is not list or len(docs)>10000:
        raise ValueError("expected an array with at most 10,000 metadata records")
    seen=set()
    rows=[]
    for d in docs:
        if type(d) is not dict or set(d)!={"id","title","caption","tags","credit"}:
            raise ValueError("expected id, title, caption, tags and credit")
        k=d["id"]; tags=d["tags"]
        if type(k) is not str or not KEY.fullmatch(k) or k in seen:
            raise ValueError("invalid or repeated asset ID")
        if type(tags) is not list or len(tags)>30 or any(type(v) is not str or len(v)>80 for v in tags):
            raise ValueError("invalid tags")
        a=[d[f] for f in ("title","caption","credit")]
        if any(type(v) is not str or len(v)>4000 for v in a):
            raise ValueError("metadata fields must be bounded text")
        seen.add(k); rows.append((k,a[0],a[1]," ".join(tags),a[2]))
    pattern=" AND ".join('"'+t.replace('"','""')+'"' for t in terms)
    cx=sqlite3.connect(":memory:")
    try:
        cx.execute("CREATE VIRTUAL TABLE inventory USING fts5(id UNINDEXED,title,caption,tags,credit UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
        cx.executemany("INSERT INTO inventory VALUES (?,?,?,?,?)",rows)
        hits=cx.execute("SELECT id,title,caption,credit FROM inventory WHERE inventory MATCH ? ORDER BY bm25(inventory,0,6,1,3,0),id LIMIT ?",(pattern,limit)).fetchall()
    finally:
        cx.close()
    return {"metadata_sha256":hashlib.sha256(raw).hexdigest(),"records":len(rows),"terms":terms,"results":[dict(zip(("id","title","caption","credit"),h)) for h in hits]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata",type=Path)
    parser.add_argument("terms")
    parser.add_argument("--limit",type=int,default=10)
    a=parser.parse_args()
    try:
        with a.metadata.open("rb") as f: raw=f.read(4*1024*1024+1)
        print(json.dumps(query(raw,a.terms,a.limit),indent=2,ensure_ascii=True))
        return 0
    except (OSError,ValueError,sqlite3.Error,RecursionError):
        print("invalid input or SQLite FTS5 unavailable",file=sys.stderr); return 2
if __name__=="__main__":sys.exit(main())
