"""Compare matched local serving latency records without operating a server."""
import argparse,hashlib,json,re,sys
from decimal import Decimal,localcontext
from pathlib import Path
LIMIT=8<<20
KEY=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')
FIELDS={'id','input_tokens','output_tokens','ttft_us','itl_us'}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def load(p):
    with p.open('rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('export exceeds 8 MiB')
    rows=json.loads(b,object_pairs_hook=unique)
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:raise ValueError('expected nonempty bounded export')
    out={}
    for x in rows:
        if not isinstance(x,dict) or set(x)!=FIELDS:raise ValueError('invalid timing record keys')
        k=x['id']
        if not isinstance(k,str) or not KEY.fullmatch(k) or k in out:raise ValueError('invalid or repeated fixture ID')
        for name,minimum,maximum in [('input_tokens',0,1000000),('output_tokens',1,100000),('ttft_us',1,10**10)]:
            if type(x[name]) is not int or not minimum<=x[name]<=maximum:raise ValueError('invalid count or first-token latency')
        a=x['itl_us']
        if not isinstance(a,list) or len(a)!=x['output_tokens']-1 or any(type(v) is not int or not 1<=v<=10**10 for v in a):
            raise ValueError('inter-token sample count or value is invalid')
        out[k]=x
    return out,hashlib.sha256(b).hexdigest()
def quantile(values,q):
    return sorted(values)[(len(values)*q+99)//100-1] if values else None
def metric(a,b,cap):
    if a is None or b is None:return dict(before=None,after=None,change_percent=None,passed=True,status='unmeasured')
    with localcontext() as c:
        c.prec=40
        pct=(Decimal(b-a)*100/Decimal(a)).quantize(Decimal('.0001'))
    passed=100*(b-a)<=cap*a
    return dict(before=a,after=b,change_percent=str(pct),passed=passed)
def compare(before,after,cap):
    a,ha=load(before);b,hb=load(after)
    if set(a)!=set(b):raise ValueError('fixture sets differ; no arbitrary intersection comparison')
    for k in a:
        if (a[k]['input_tokens'],a[k]['output_tokens'])!=(b[k]['input_tokens'],b[k]['output_tokens']):
            raise ValueError(f'fixture token counts differ: {k}')
    aa=[v['ttft_us'] for v in a.values()];bb=[v['ttft_us'] for v in b.values()]
    ai=[t for v in a.values() for t in v['itl_us']];bi=[t for v in b.values() for t in v['itl_us']]
    # ITL pools individual generated-token intervals; the report declares this weighting.
    measures={}
    for label,l,r in [('first_token',aa,bb),('inter_token',ai,bi)]:
        for q in (50,95):
            measures[f'{label}_p{q}_us']=metric(quantile(l,q),quantile(r,q),cap)
    gates=['first_token_p95_us','inter_token_p95_us']
    return dict(before_sha256=ha,after_sha256=hb,matched_requests=len(a),inter_token_samples=len(ai),
                permitted_tail_increase_percent=cap,measures=measures,passed=all(measures[k]['passed'] for k in gates))
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('before',type=Path);p.add_argument('after',type=Path)
    p.add_argument('--max-tail-increase',type=int,default=0)
    a=p.parse_args()
    try:
        if not 0<=a.max_tail_increase<=1000:raise ValueError('expected percentage from 0 through 1000')
        r=compare(a.before,a.after,a.max_tail_increase);print(json.dumps(r,indent=2))
        return 0 if r['passed'] else 1
    except (OSError,ValueError,RecursionError) as e:
        print(f'BatchLatency: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
