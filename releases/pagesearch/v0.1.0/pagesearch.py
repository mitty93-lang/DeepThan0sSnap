"""Index explicitly listed local HTML and search page text offline."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import hashlib
import json
import math
from pathlib import Path
import re
import sys

STOP={'script','style','template','svg','noscript','iframe','head','nav','footer'}
BLOCK={'p','article','section','main','div','br','h1','h2','h3','li','td','blockquote','tr','pre'}
INDIVIDUAL=1<<20
MAX_TOTAL=16<<20
MAX_PAGES=500

class Visible(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden=[]
        self.parts=[]
    def handle_starttag(self,tag,attrs):
        if tag in STOP:
            self.hidden.append(tag)
        elif not self.hidden and tag in BLOCK:
            self.parts.append(' ')
    def handle_startendtag(self,tag,attrs):
        if not self.hidden and tag in BLOCK:
            self.parts.append(' ')
    def handle_endtag(self,tag):
        if self.hidden and self.hidden[-1]==tag:
            self.hidden.pop()
        elif not self.hidden and tag in BLOCK:
            self.parts.append(' ')
    def handle_data(self,data):
        if not self.hidden:
            self.parts.append(data)

def tokens(text):
    return re.findall(r"[^\W_]+",text.casefold())

def read(path,limit):
    with path.open('rb') as f:
        b=f.read(limit+1)
    if len(b)>limit:
        raise ValueError(f'size limit: {path.name}')
    return b

def index(base, paths):
    labels=set()
    if not 1<=len(paths)<=MAX_PAGES:
        raise ValueError('select between 1 and 500 HTML files')
    root=base.resolve(strict=True)
    if not root.is_dir():
        raise ValueError('root must be a local directory')
    docs=[]
    remaining=MAX_TOTAL
    for arg in sorted(paths):
        p=(root/arg).resolve(strict=True)
        if not p.is_relative_to(root) or p.suffix.lower() not in ('.html','.htm') or not p.is_file():
            raise ValueError('each input must be an HTML file within the root')
        label=p.relative_to(root).as_posix()
        if label in labels:
            raise ValueError('duplicate page')
        labels.add(label)
        raw=read(p,min(remaining,INDIVIDUAL))
        remaining-=len(raw)
        v=Visible()
        v.feed(raw.decode('utf-8-sig'))
        v.close()
        body=' '.join(''.join(v.parts).split())
        docs.append(dict(page=label,sha256=hashlib.sha256(raw).hexdigest(),body=body))
    return dict(schema='pagesearch.v1',pages=docs)

def search(saved, query, limit):
    if not isinstance(saved,dict) or saved.get('schema')!='pagesearch.v1' or not isinstance(saved.get('pages'),list):
        raise ValueError('unrecognized index')
    if not 1<=len(saved['pages'])<=MAX_PAGES or not 1<=limit<=100 or len(query)>1000:
        raise ValueError('invalid page, limit or query size')
    terms=set(tokens(query))
    if not terms:
        raise ValueError('query has no searchable text')
    docs=[]; labels=set(); counts=Counter()
    for d in saved['pages']:
        if not isinstance(d,dict) or not all(isinstance(d.get(k),str) for k in ('page','body','sha256')) or d['page'] in labels or not re.fullmatch('[0-9a-f]{64}',d['sha256']):
            raise ValueError('invalid page record')
        labels.add(d['page'])
        ts=tokens(d['body']); tf=Counter(ts)
        counts.update(tf.keys() & terms)
        docs.append((d,tf,len(ts)))
    mean=sum(n for _,_,n in docs)/len(docs) or 1
    results=[]
    for d,tf,n in docs:
        hit=sorted(terms & tf.keys())
        if not hit:
            continue
        score=0.0
        for t in hit:
            df=counts[t]
            idf=math.log1p((len(docs)-df+0.5)/(df+0.5))
            score+=idf*(tf[t]*2.2/(tf[t]+1.2*(0.25+0.75*n/mean)))
        body=d['body']
        first=next((m for m in re.finditer(r"[^\W_]+",body) if m.group().casefold() in terms),None)
        offset=max(0,first.start()-55) if first else 0
        results.append(dict(page=d['page'],sha256=d['sha256'],score=score,matched=hit,excerpt=body[offset:offset+180]))
    results.sort(key=lambda r:(-r['score'],r['page']))
    return dict(query=query,ranker='BM25 k1=1.2 b=0.75',results=results[:limit])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('index'); a.add_argument('root',type=Path);a.add_argument('pages',nargs='+')
    a=sub.add_parser('search');a.add_argument('index',type=Path);a.add_argument('query');a.add_argument('--limit',type=int,default=10)
    args=p.parse_args()
    try:
        value=index(args.root,args.pages) if args.mode=='index' else search(json.loads(read(args.index,MAX_TOTAL*4)),args.query,args.limit)
        print(json.dumps(value,indent=2,allow_nan=False))
        return 0
    except (ValueError,OSError,RecursionError) as e:
        print(f'PageSearch: {e}',file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
