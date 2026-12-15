# SPDX-License-Identifier: MIT
import json,sys
def solve(data):
    samples,minimum=data
    if type(samples) is not list or type(minimum) is not int or minimum<1 or any(type(x) is not int or x<0 for x in samples): raise ValueError()
    gaps=[]
    start=None
    for index,count in enumerate(samples+[minimum]):
        if count<minimum and start is None: start=index
        if count>=minimum and start is not None:
            gaps.append([start,index])
            start=None
    return gaps

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap',file=sys.stderr)
    try:print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
