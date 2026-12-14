"""Compare matched serverless and dedicated Fireworks inference measurements."""
import argparse,hashlib,json,re,sys
from pathlib import Path
from fractions import Fraction

ID=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,95}")
HEX=re.compile(r"[0-9a-f]{64}")
def keys(x,k):
    if not isinstance(x,dict) or set(x)!=set(k.split()):raise ValueError('unexpected fields')
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def read_trials(items):
    if not isinstance(items,list) or not 1<=len(items)<=10000:raise ValueError('expected no more than 10,000 trials')
    out={}
    for r in items:
        keys(r,'case model_snapshot request_hash status elapsed_ms output_tokens')
        i=r['case']
        if not isinstance(i,str) or not ID.fullmatch(i) or i in out:raise ValueError('invalid or duplicate case')
        for field in ('model_snapshot','request_hash'):
            if not isinstance(r[field],str) or not HEX.fullmatch(r[field]):raise ValueError('expected lowercase digest')
        if type(r['status']) is not int or not 100<=r['status']<=599:raise ValueError('invalid HTTP status')
        if type(r['elapsed_ms']) is not int or not 1<=r['elapsed_ms']<=3600000:raise ValueError('invalid measured duration')
        n=r['output_tokens']
        if 200<=r['status']<300:
            if type(n) is not int or not 0<=n<=1000000:raise ValueError('successful rows require output token count')
        elif n is not None:raise ValueError('failure row must use null tokens')
        out[i]=r
    return out
def run(d):
    keys(d,'serverless dedicated')
    a,b=(read_trials(d[s]) for s in ('serverless','dedicated'))
    if set(a)!=set(b):raise ValueError('case sets do not match')
    good=[]
    misses=[]
    for k in sorted(a):
        va,vb=a[k],b[k]
        if any(va[p]!=vb[p] for p in ('model_snapshot','request_hash')):raise ValueError('snapshot or request mismatch in paired case')
        if all(200<=x['status']<300 for x in (va,vb)):good.append((va,vb))
        else:misses.append(dict(case=k,serverless_status=va['status'],dedicated_status=vb['status']))
    def pct(values,i):
        return sorted(values)[(len(values)*i+99)//100-1]
    arms={}
    for i,name in enumerate(('serverless','dedicated')):
        if not good:
            arms[name]=None;continue
        l=[x[i]['elapsed_ms'] for x in good]
        arms[name]=dict(p50_ms=pct(l,50),p95_ms=pct(l,95),
                        aggregate_tokens_per_second=str(Fraction(sum(x[i]['output_tokens'] for x in good)*1000,sum(l))))
    delta=[y['elapsed_ms']-x['elapsed_ms'] for x,y in good]
    return dict(schema='deepthan0ssnap.tier-compare.v1',cases=len(a),both_successful=len(good),arm_statistics=arms,
                paired_delta_p50_ms=pct(delta,50) if delta else None,failures=misses)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);a=p.parse_args()
    try:
        with a.capture.open('rb') as f:raw=f.read((8<<20)+1)
        if len(raw)>8<<20:raise ValueError('input exceeds 8 MiB')
        r=run(json.loads(raw.decode(),object_pairs_hook=unique));r['input_sha256']=hashlib.sha256(raw).hexdigest()
    except (OSError,ValueError,RecursionError) as e:
        print(f'Capture rejected: {e}',file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True,indent=2));return int(bool(r['failures']))
if __name__=='__main__':sys.exit(main())
