# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
from fractions import Fraction
import sys,json

def fit(data):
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
            indices=range(max(0,-d),min(len(a),len(a)-d))
            delta=sorted(x-y for i in indices for x,y in zip(a[i][-k:],b[i+d][:k]))
            n=len(delta)
            low,high=delta[(n-1)//2],delta[n//2]
            error=Fraction(sum(abs(x-low) for x in delta),n)
            scores.append((error,[k,d,low,high]))
    best=min(scores)[0]
    return dict(matches=[entry for error,entry in scores if error==best],error=str(best))

def solve(data):
    if type(data)!=dict or 'min_rows' not in data:raise ValueError()
    data=data.copy()
    required=data.pop('min_rows')
    base=fit(data)
    h=len(data['left'])
    if type(required)!=int or not 1<=required<=h:raise ValueError()
    data['shift']=min(data['shift'],h-required)
    best=fit(data)
    return dict(original=base,constrained=best,rows=[h-abs(t[1]) for t in best['matches']])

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
