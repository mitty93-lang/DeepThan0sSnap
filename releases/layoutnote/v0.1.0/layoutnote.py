"""Turn local Tesseract TSV into a line layout and word-confidence review."""
import argparse,hashlib,json,re,sys
from decimal import Decimal
from pathlib import Path
HEADER='level page_num block_num par_num line_num word_num left top width height conf text'.split()
def integer(x):
 if not re.fullmatch(r'[0-9]{1,7}',x):raise ValueError('invalid TSV integer')
 return int(x)
def confidence(x):
 if not re.fullmatch(r'[0-9]{1,3}(?:\.[0-9]{1,9})?',x):raise ValueError('invalid word confidence')
 v=Decimal(x)
 if not Decimal(0)<=v<=Decimal(100):raise ValueError('confidence out of bounds')
 return v
def scan(raw,threshold):
 if len(raw)>16<<20:raise ValueError('TSV exceeds 16 MiB')
 rows=raw.decode('utf-8-sig').splitlines()
 if not rows or rows[0].split('\t')!=HEADER or len(rows)>100001:raise ValueError('invalid TSV header or row count')
 pages={};lines={};seen=set();flagged=0;total=0
 for s in rows[1:]:
  v=s.split('\t',11)
  if len(v)!=12:raise ValueError('invalid TSV row width')
  level,p,b,q,l,w,left,top,width,height=map(integer,v[:10])
  if not 1<=level<=5 or p<1:raise ValueError('invalid hierarchy')
  if level==1:
   if p in pages or not width or not height:raise ValueError('invalid page region')
   pages[p]=(left,top,width,height);continue
  if p not in pages:raise ValueError('region appears before page')
  if level!=5:continue
  if not min(b,q,l,w,width,height) or not v[11].strip():raise ValueError('invalid word region')
  key=(p,b,q,l,w)
  if key in seen:raise ValueError('repeated word ID')
  seen.add(key)
  x,y,ww,hh=pages[p]
  if left<x or top<y or left+width>x+ww or top+height>y+hh:raise ValueError('word box outside page')
  cf=confidence(v[10]); low=cf<threshold
  flagged+=low;total+=1
  lines.setdefault(key[:-1],[]).append(dict(word=w,text=v[11],box=[left,top,width,height],
                                         confidence=str(cf),review=low))
 if not pages:raise ValueError('no pages')
 out=[]
 for k,items in sorted(lines.items()):
  items.sort(key=lambda d:d['word']); p,b,q,l=k
  x=min(w['box'][0]for w in items);y=min(w['box'][1]for w in items)
  xx=max(w['box'][0]+w['box'][2]for w in items);yy=max(w['box'][1]+w['box'][3]for w in items)
  out.append(dict(page=p,block=b,paragraph=q,line=l,box=[x,y,xx-x,yy-y],text=' '.join(w['text']for w in items),words=items))
 return dict(schema='deepthan0ssnap.layoutnote.v1',pages=len(pages),words=total,review_words=flagged,threshold=str(threshold),
             lines=out,source_tsv_sha256=hashlib.sha256(raw).hexdigest())
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('tsv',type=Path);p.add_argument('--review-below',default='80');a=p.parse_args()
 try:
  threshold=confidence(a.review_below)
  with a.tsv.open('rb')as f:raw=f.read((16<<20)+1)
  r=scan(raw,threshold)
 except (OSError,ValueError)as e:
  print(f'Cannot review TSV: {e}',file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True,ensure_ascii=True))
 return 0
if __name__=='__main__':sys.exit(main())
