"""Checksum-bound local IrisDesk predictions for explicit CSV measurements."""
import argparse,csv,hashlib,io,json,math,re,sys
from pathlib import Path
from irisdesk import predict
HEADER=['id','sepal_length_cm','sepal_width_cm','petal_length_cm','petal_width_cm']
def read(p,limit):
 with p.open('rb') as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError('file exceeds bound')
 return b
def valid_num(x):return type(x) in (float,int) and math.isfinite(x)
def model(p,pin):
 b=read(p,64000)
 if not re.fullmatch(r'[a-f0-9]{64}',pin) or hashlib.sha256(b).hexdigest()!=pin:raise ValueError('model SHA-256 mismatch')
 m=json.loads(b)
 if m['schema']!='irisdesk-1' or set(m['centroids'])!={'Iris-setosa','Iris-versicolor','Iris-virginica'}:raise ValueError('invalid model labels')
 for a in [m['scale'],m['lo'],m['hi'],*m['centroids'].values()]:
  if not isinstance(a,list) or len(a)!=4 or not all(valid_num(v) for v in a):raise ValueError('invalid model vector')
 if any(v<=0 for v in m['scale']) or any(lo>=hi for lo,hi in zip(m['lo'],m['hi'])):raise ValueError('invalid model envelope')
 if any(not all(lo<=v<=hi for v,lo,hi in zip(c,m['lo'],m['hi'])) for c in m['centroids'].values()):raise ValueError('centroid outside declared bounds')
 return m
def run(m,b):
 reader=csv.reader(io.StringIO(b.decode('utf8'),newline=''),strict=True)
 if next(reader,None)!=HEADER:raise ValueError('expected exact header with centimeters')
 seen=set();rows=[]
 for line in reader:
  if len(line)!=5 or len(rows)>=100 or not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',line[0]) or line[0] in seen:raise ValueError('invalid or duplicate row ID')
  ident=line[0];seen.add(ident)
  p=predict(m,[float(x) for x in line[1:]])
  outside=p['out_of_training_range']
  rows.append(dict(id=ident,status='review_out_of_training_range' if outside else 'predicted',label=None if outside else p['label']))
 if not rows:raise ValueError('empty batch')
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('weights',type=Path);p.add_argument('sha256');p.add_argument('features',type=Path);a=p.parse_args()
 try:
  b=read(a.features,64000);r=run(model(a.weights,a.sha256),b)
  print(json.dumps(dict(model_sha256=a.sha256,features_sha256=hashlib.sha256(b).hexdigest(),rows=r),sort_keys=True))
 except (OSError,ValueError,KeyError,TypeError,csv.Error,RecursionError) as e:print(f'IrisDesk batch: {e}',file=sys.stderr);raise SystemExit(2)
