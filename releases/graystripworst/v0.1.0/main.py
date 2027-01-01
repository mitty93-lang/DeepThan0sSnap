# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
from fractions import Fraction
import sys,json

def solve(data):
    if type(data)!=dict or set(data)!={'left','right','minimum','maximum','shift'}:raise ValueError()
    a,b,lo,hi=(data[k] for k in ('left','right','minimum','maximum'))
    if type(lo)!=int or type(hi)!=int or not 1<=lo<=hi<=128:raise ValueError()
    for image in (a,b):
        if type(image)!=list or not 1<=len(image)<=128:raise ValueError()
        for row in image:
            if type(row)!=list or not hi<=len(row)<=2048 or len(row)!=len(image[0]) or any(type(x)!=int or not 0<=x<=255 for x in row):raise ValueError()
    if len(a)!=len(b):raise ValueError()
    radius=data['shift']
    if type(radius)!=int or not 0<=radius<=min(8,len(a)-1):raise ValueError()
    scores=[]
    for k in range(lo,hi+1):
        for d in range(-radius,radius+1):
            delta=[x-y for i in range(len(a)) if 0<=i+d<len(a) for x,y in zip(a[i][-k:],b[i+d][:k])]
            lower,upper=min(delta),max(delta)
            for offset in range((lower+upper)//2,(lower+upper+1)//2+1):
                worst=max(upper-offset,offset-lower)
                mean=Fraction(sum(abs(x-offset) for x in delta),len(delta))
                scores.append(((worst,mean),[k,d,offset]))
    best=min(scores)[0]
    return dict(worst=best[0],mean=str(best[1]),matches=[m for score,m in scores if score==best])

def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError
    return dict(pairs)

if __name__=='__main__':
    import json
    try:
        raw=sys.stdin.buffer.read(8388609)
        if len(raw)>8388608:
            raise ValueError
        print(json.dumps(solve(json.loads(raw.decode('utf8'),object_pairs_hook=unique))))
    except (ValueError,RecursionError):
        print('Invalid input. See README.md for allowed values.',file=sys.stderr)
        sys.exit(2)
