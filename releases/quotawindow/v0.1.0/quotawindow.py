"""Model Foundry Fireworks pool allocations and a hypothetical 60-second workload."""
import argparse,hashlib,json,re,sys
from collections import Counter,deque
from pathlib import Path

POOLS={'global_standard','data_zone_standard'}
ID=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
def keys(d,k):
 if not isinstance(d,dict)or set(d)!=set(k.split()):raise ValueError('unexpected fields')
def integer(n,lo=0,hi=10**12):
 if type(n)is not int or not lo<=n<=hi:raise ValueError('bounded integers required')
 return n
def unique(items):
 d={}
 for k,v in items:
  if k in d:raise ValueError('duplicate key')
  d[k]=v
 return d
def model(d):
 keys(d,'pools deployments requests')
 if not isinstance(d['pools'],dict)or set(d['pools'])!=POOLS:raise ValueError('require two separate Foundry pools')
 pools={p:integer(v)for p,v in d['pools'].items()}
 deployments=d['deployments']
 if not isinstance(deployments,dict)or not 1<=len(deployments)<=1000:raise ValueError('require 1–1000 deployments')
 by_pool=Counter();ceiling={};ledger={}
 for k,r in deployments.items():
  if not ID.fullmatch(k):raise ValueError('invalid deployment ID')
  keys(r,'pool allocated_tpm model_ceiling_tpm declared_active_tpm')
  p=r['pool']
  if not isinstance(p,str)or p not in pools:raise ValueError('unknown quota pool')
  a,c,t=[integer(r[x],1)for x in ('allocated_tpm','model_ceiling_tpm','declared_active_tpm')]
  by_pool[p]+=a
  ceiling[k]=min(a,c,t)
  ledger[k]=deque()
 sums={p:dict(total_allocated=by_pool[p],limit=pools[p],headroom=pools[p]-by_pool[p])for p in sorted(pools)}
 req=d['requests'];active=Counter();results=[]; prior=-1
 if not isinstance(req,list)or len(req)>20000:raise ValueError('expected at most 20,000 requests')
 for i,x in enumerate(req,1):
  keys(x,'at_second deployment input_tokens')
  s=integer(x['at_second']); k=x['deployment'];n=integer(x['input_tokens'],1)
  if s<prior or not isinstance(k,str)or k not in ledger:raise ValueError('unknown deployment or nonchronological traffic')
  prior=s;q=ledger[k]
  while q and q[0][0]<=s-60:
   _,t=q.popleft();active[k]-=t
  available=ceiling[k]-active[k]
  if n<=available:
   q.append((s,n));active[k]+=n;status='fits_model'
  else:status='over_model_limit'
  results.append(dict(request=i,deployment=k,at_second=s,available_before=available,status=status))
 return dict(schema='deepthan0ssnap.quota-window.v1',pools=sums,deployment_modeled_input_tpm=ceiling,
             rejected=sum(x['status']!='fits_model'for x in results),requests=results)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('scenario',type=Path);a=p.parse_args()
 try:
  with a.scenario.open('rb')as f:raw=f.read((4<<20)+1)
  if len(raw)>4<<20:raise ValueError('input exceeds 4 MiB')
  r=model(json.loads(raw.decode(),object_pairs_hook=unique));r['input_sha256']=hashlib.sha256(raw).hexdigest()
 except (OSError,ValueError,RecursionError)as e:
  print(f'Scenario rejected: {e}',file=sys.stderr);return 2
 print(json.dumps(r,sort_keys=True,indent=2));return int(bool(r['rejected']or any(x['headroom']<0 for x in r['pools'].values())))
if __name__=='__main__':sys.exit(main())
