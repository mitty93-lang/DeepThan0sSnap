# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
"""Score horizontal overlap widths using exact grayscale absolute deviations."""
from fractions import Fraction
import sys,json

def solve(data):
    if type(data)!=dict or set(data)!={'left','right','minimum','maximum'}:raise ValueError()
    a,b,lo,hi=(data[k] for k in ('left','right','minimum','maximum'))
    if type(lo)!=int or type(hi)!=int or not 1<=lo<=hi<=512:raise ValueError()
    for image in (a,b):
        if type(image)!=list or not 1<=len(image)<=256:raise ValueError()
        for row in image:
            if type(row)!=list or not hi<=len(row)<=2048 or len(row)!=len(image[0]) or any(type(x)!=int or not 0<=x<=255 for x in row):raise ValueError()
    if len(a)!=len(b):raise ValueError()
    scores={}
    for k in range(lo,hi+1):
        error=sum(abs(x-y) for r,s in zip(a,b) for x,y in zip(r[-k:],s[:k]))
        scores[k]=Fraction(error,len(a)*k)
    best=min(scores.values())
    choices=[k for k,v in scores.items() if v==best]
    return dict(widths=choices,mean_absolute_error=str(best),unique=len(choices)==1)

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
