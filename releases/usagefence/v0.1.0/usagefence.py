"""Check a candidate model-improvement manifest against pinned local eligibility."""
import argparse,hashlib,json,re,sys
from collections import defaultdict
from pathlib import Path
HEX=re.compile(r'[a-f0-9]{64}')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,95}')
SPLITS=('train','validation','test')
def exact(d,k):
 if not isinstance(d,dict)or set(d)!=set(k.split()):raise ValueError('unexpected input fields')
def unique(items):
 d={}
 for k,v in items:
  if k in d:raise ValueError('duplicate JSON key')
  d[k]=v
 return d
def tag(x,p):
 return isinstance(x,str)and p.fullmatch(x)
def read(raw):
 if len(raw)>8<<20:raise ValueError('input exceeds 8 MiB')
 return json.loads(raw.decode(),object_pairs_hook=unique)
def verify(elig_raw,candidate_raw,pinned):
 e_sha=hashlib.sha256(elig_raw).hexdigest()
 if not tag(pinned,HEX)or e_sha!=pinned:raise ValueError('eligibility digest does not match reviewed pin')
 el,can=read(elig_raw),read(candidate_raw)
 exact(el,'eligible');exact(can,'records')
 a,b=el['eligible'],can['records']
 if not isinstance(a,dict)or len(a)>50000 or not isinstance(b,list)or not 1<=len(b)<=20000:
  raise ValueError('manifest size outside scope')
 for k,meta in a.items():
  exact(meta,'subject content_sha256')
  if not tag(k,ID)or not tag(meta['subject'],ID)or not tag(meta['content_sha256'],HEX):raise ValueError('invalid eligible record')
 code=defaultdict(set);ids=defaultdict(list);subjects=defaultdict(dict);digests=defaultdict(dict)
 counts={k:0 for k in SPLITS}
 for i,r in enumerate(b,1):
  exact(r,'id subject content_sha256 split')
  k,q,h,p=[r[z]for z in ('id','subject','content_sha256','split')]
  if not tag(k,ID)or not tag(q,ID)or not tag(h,HEX)or p not in SPLITS:raise ValueError('invalid candidate row')
  ids[k].append(i);counts[p]+=1
  subjects[q][i]=p;digests[h][i]=p
  expected=a.get(k)
  if expected is None:code[i].add('no_current_eligibility')
  else:
   if expected['subject']!=q:code[i].add('subject_mismatch')
   if expected['content_sha256']!=h:code[i].add('content_digest_mismatch')
 for rows in ids.values():
  if len(rows)>1:
   for i in rows:code[i].add('duplicate_record')
 for groups,reason in ((subjects,'subject_cross_split'),(digests,'content_cross_split')):
  for rows in groups.values():
   if len(set(rows.values()))>1:
    for i in rows:code[i].add(reason)
 return dict(schema='deepthan0ssnap.usage-fence.v1',eligibility_sha256=e_sha,candidate_sha256=hashlib.sha256(candidate_raw).hexdigest(),
             declared_rows=len(b),split_counts=counts,review_rows=len(code),
             findings=[dict(candidate_row=k,codes=sorted(v))for k,v in sorted(code.items())])
def file(p):
 with p.open('rb')as f:return f.read((8<<20)+1)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('eligibility',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--eligibility-sha256',required=True);a=p.parse_args()
 try:r=verify(file(a.eligibility),file(a.candidate),a.eligibility_sha256)
 except (ValueError,OSError,RecursionError)as e:
  print(f'Manifest rejected: {e}',file=sys.stderr);return 2
 print(json.dumps(r,indent=2,sort_keys=True));return int(bool(r['review_rows']))
if __name__=='__main__':sys.exit(main())
