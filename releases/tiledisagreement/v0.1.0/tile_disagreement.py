# SPDX-License-Identifier: MIT
"""Track sample coverage and grayscale range before blending aligned fragments."""
def solve(data):
    width,fragments=data
    if type(width) is not int or not 1<=width<=1000000 or type(fragments) is not list: raise ValueError()
    stats=[None]*width
    for offset,pixels in fragments:
        if type(offset) is not int or offset<0 or type(pixels) is not list or not pixels or offset+len(pixels)>width:
            raise ValueError()
        for index,value in enumerate(pixels,offset):
            if type(value) is not int or not 0<=value<=255: raise ValueError()
            old=stats[index]
            stats[index]=[1,value,value] if old is None else [old[0]+1,min(old[1],value),max(old[2],value)]
    return [None if row is None else {"samples":row[0],"range":row[2]-row[1]} for row in stats]

if __name__=='__main__':
    import json,sys
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
