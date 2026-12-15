# SPDX-License-Identifier: MIT
import json,sys

def solve(data):
    width, fragments = data
    if type(width) is not int or not 1<=width<=1000000 or type(fragments) is not list: raise ValueError()
    totals, weights = [0]*width, [0]*width
    for start,weight,pixels in fragments:
        if type(start) is not int or start<0 or type(weight) is not int or not 1<=weight<=1000000:
            raise ValueError()
        if type(pixels) is not list or not pixels or start+len(pixels)>width: raise ValueError()
        for i,pixel in enumerate(pixels,start):
            if type(pixel) is not int or not 0<=pixel<=255: raise ValueError()
            totals[i]+=weight*pixel
            weights[i]+=weight
    return [total/weight if weight else None for total,weight in zip(totals,weights)]

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError): sys.exit(2)
