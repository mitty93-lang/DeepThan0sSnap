"""Compare two declared rounding models for local WAV billing experiments."""
import argparse,hashlib,io,json,re,sys,wave
from fractions import Fraction
from decimal import Decimal,localcontext
from pathlib import Path

NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.wav\Z',re.I)
PRICE=re.compile(r'(?:0|[1-9][0-9]{0,5})(?:\.[0-9]{1,8})?\Z')
MAX_BYTES=64<<20
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def read(p,maxsize):
    with p.open('rb') as f:b=f.read(maxsize+1)
    if len(b)>maxsize:raise ValueError('input exceeds limit')
    return b
def length(raw):
    with wave.open(io.BytesIO(raw),'rb') as r:
        frames,ch,width,hz=r.getnframes(),r.getnchannels(),r.getsampwidth(),r.getframerate()
        if not 8000<=hz<=192000 or ch not in (1,2) or width not in (1,2,3,4) or frames<1:
            raise ValueError('unsupported PCM WAV parameters')
        left=frames
        while left:
            n=min(left,16384)
            if len(r.readframes(n))!=n*ch*width:raise ValueError('truncated PCM WAV')
            left-=n
        return frames,hz
def ceil(v):return (v.numerator+v.denominator-1)//v.denominator
def exact(q):return dict(numerator=q.numerator,denominator=q.denominator)
def report(root,plan):
    root=root.resolve(strict=True)
    p=json.loads(read(plan,1<<20),object_pairs_hook=unique)
    if not isinstance(p,dict) or set(p)!={'currency','quantum_seconds','minimum_quanta','rate_per_quantum','clips'}:
        raise ValueError('invalid plan schema')
    cur,q,m,r,clips=(p[k] for k in ('currency','quantum_seconds','minimum_quanta','rate_per_quantum','clips'))
    if not isinstance(cur,str) or not re.fullmatch('[A-Z]{3}',cur):raise ValueError('invalid currency label')
    if type(q) is not int or not 1<=q<=3600 or type(m) is not int or not 0<=m<=1000:
        raise ValueError('invalid quantum or minimum')
    if not isinstance(r,str) or not PRICE.fullmatch(r):raise ValueError('rate must be a bounded exact decimal string')
    if not isinstance(clips,list) or not 1<=len(clips)<=100:raise ValueError('expected 1–100 files')
    rate=Decimal(r);total=Fraction();used=0;seen=set();rows=[]
    for row in clips:
        if not isinstance(row,dict) or set(row)!={'file','sha256'}:raise ValueError('invalid clip record')
        name,d=row['file'],row['sha256']
        if not isinstance(name,str) or not NAME.fullmatch(name) or name.casefold() in seen:
            raise ValueError('invalid or repeated relative WAV basename')
        seen.add(name.casefold())
        f=root/name
        if f.resolve(strict=True)!=f or not f.is_file():raise ValueError('nonfile or alias refused')
        raw=read(f,MAX_BYTES-used);used+=len(raw)
        if hashlib.sha256(raw).hexdigest()!=d:raise ValueError('clip digest mismatch')
        frames,hz=length(raw);sec=Fraction(frames,hz);total+=sec
        rows.append(dict(file=name,sha256=d,frames=frames,sample_rate=hz,exact_seconds=exact(sec),quanta=max(m,ceil(sec/q))))
    per=sum(x['quanta'] for x in rows);pooled=max(m,ceil(total/q))
    with localcontext() as ctx:
        ctx.prec=48
        amt=lambda n:format(n*rate,'f')
        return dict(currency=cur,quantum_seconds=q,minimum_quanta=m,rate_per_quantum=r,verified_seconds=exact(total),
                    per_clip_quanta=per,pooled_quanta=pooled,per_clip_cost=amt(per),pooled_cost=amt(pooled),rounding_difference=amt(per-pooled),clips=rows)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('plan',type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(report(a.root,a.plan),indent=2,allow_nan=False));return 0
    except (OSError,ValueError,EOFError,wave.Error,RecursionError) as e:
        print(f'FrameTariff: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
