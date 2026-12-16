"""Train and run an offline open-weight Fisher iris model."""
import argparse, hashlib, json, math, statistics, sys
from pathlib import Path
def digest(b):return hashlib.sha256(b).hexdigest()
def emit(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def vec(row):
 if not isinstance(row,list) or len(row)!=4 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<x<20 for x in row):raise ValueError('expected four positive finite centimeter measurements')
 return row
def train(path):
 raw=path.read_bytes(); data=[]
 for line in raw.decode('ascii').splitlines():
  if not line.strip():continue
  *x,y=line.split(',');data.append((vec([float(v) for v in x]),y))
 assert len(data)==150
 groups={}
 for i,(x,y) in enumerate(data):
  k=tuple(x)
  if k in groups and groups[k][0]!=y:raise ValueError('conflicting duplicate')
  groups.setdefault(k,(y,[]))[1].append(i)
 hold=set()
 for c in sorted({y for x,y in data}):
  cand=sorted((x for x,(y,_) in groups.items() if y==c),key=lambda x:digest(emit(x).encode()))
  for x in cand[:10]:hold.update(groups[x][1])
 fits=[(x,y) for i,(x,y) in enumerate(data) if i not in hold]
 scale=[statistics.pstdev(x[j] for x,y in fits) for j in range(4)]
 centroids={c:[statistics.mean(x[j] for x,y in fits if c==y) for j in range(4)] for c in sorted({y for x,y in fits})}
 model=dict(schema='irisdesk-1',source_sha256=digest(raw),scale=scale,centroids=centroids,lo=[min(x[j] for x,y in fits) for j in range(4)],hi=[max(x[j] for x,y in fits) for j in range(4)],holdout_indexes=sorted(hold),training_rows=len(fits))
 return model,data
def predict(m,x):
 x=vec(x)
 distances=sorted((sum(((a-b)/scale)**2 for a,b,scale in zip(x,c,m['scale'])),y) for y,c in m['centroids'].items())
 return dict(label=distances[0][1],out_of_training_range=any(not lo<=v<=hi for lo,v,hi in zip(m['lo'],x,m['hi'])),margin=round(distances[1][0]-distances[0][0],6))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('train','evaluate','predict'));p.add_argument('file',type=Path);p.add_argument('input',type=Path,nargs='?');a=p.parse_args()
 if a.mode=='predict':
  if a.input is None or a.input.stat().st_size>64000:raise ValueError('supply bounded JSON batch')
  m=json.loads(a.file.read_bytes());assert m['schema']=='irisdesk-1';q=json.loads(a.input.read_bytes())
  if not isinstance(q,list) or not 1<=len(q)<=100:raise ValueError('invalid batch size')
  out=[predict(m,x) for x in q]
 else:
  m,data=train(a.file)
  if a.mode=='train':out=m
  else:
   hold=set(m['holdout_indexes']);count=statistics.multimode(y for i,(x,y) in enumerate(data) if i not in hold);base=sorted(count)[0]
   rows=[dict(row=i,truth=y,**predict(m,x)) for i,(x,y) in enumerate(data) if i in hold]
   out=dict(held_out=len(rows),training_rows=m['training_rows'],correct=sum(r['truth']==r['label'] for r in rows),baseline_correct=sum(r['truth']==base for r in rows),majority_baseline=base,rows=rows)
 print(emit(out),end='')
if __name__=='__main__':
 try:main()
 except (OSError,ValueError,TypeError,KeyError,AssertionError,IndexError,RecursionError) as e:print(f'IrisDesk: {e or "invalid model or corpus"}',file=sys.stderr);raise SystemExit(2)
