# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
from fractions import Fraction
import sys,json

def align(data):
    if type(data)!=dict or set(data)!={'left','right','minimum','maximum','shift','tolerance','required'}:raise ValueError()
    a,b,lo,hi=(data[k] for k in ('left','right','minimum','maximum'))
    if type(lo)!=int or type(hi)!=int or not 1<=lo<=hi<=32:raise ValueError()
    for image in (a,b):
        if type(image)!=list or not 1<=len(image)<=32:raise ValueError()
        for row in image:
            if type(row)!=list or not hi<=len(row)<=256 or len(row)!=len(image[0]) or any(type(x)!=int or not 0<=x<=255 for x in row):raise ValueError()
    if len(a)!=len(b):raise ValueError()
    radius=data['shift']
    if type(radius)!=int or not 0<=radius<=min(8,len(a)-1):raise ValueError()
    t=data['tolerance']
    if type(t)!=int or not 0<=t<=255:raise ValueError()
    required=data["required"]
    if type(required)!=int or not 1<=required<=lo:raise ValueError()
    best=0
    matches=[]
    for k in range(lo,hi+1):
        for d in range(-radius,radius+1):
            change=[0]*512
            for i in range(len(a)):
                if 0<=i+d<len(a):
                    diffs=[x-y for x,y in zip(a[i][-k:],b[i+d][:k])]
                    from collections import deque
                    low,high=deque(),deque()
                    intervals=[]
                    for q,v in enumerate(diffs):
                        for queue,sign in ((low,1),(high,-1)):
                            while queue and queue[0]<=q-required:queue.popleft()
                            while queue and sign*diffs[queue[-1]]>=sign*v:queue.pop()
                            queue.append(q)
                        if q+1>=required:
                            start=max(0,diffs[high[0]]+255-t)
                            end=min(510,diffs[low[0]]+255+t)
                            if start<=end:intervals.append((start,end))
                    last=-1
                    for start,end in sorted(intervals):
                        if end>last:
                            change[max(last+1,start)]+=1
                            change[end+1]-=1
                            last=end
            total=0
            for j in range(511):
                total+=change[j]
                if total>best:
                    best=total
                    matches=[]
                if total and total==best:
                    if matches and matches[-1][:2]==[k,d] and matches[-1][3]==j-256:
                        matches[-1][3]+=1
                    else:matches.append([k,d,j-255,j-255])
    return dict(rows=best,matches=matches)

def single(data):
    if type(data)!=dict or 'target' not in data or 'tolerance' in data:raise ValueError()
    target=data['target']
    base={k:v for k,v in data.items() if k!='target'}
    def trial(t):return align(dict(base,tolerance=t))
    if type(target)!=int or not 1<=target<=32:raise ValueError()
    if trial(255)['rows']<target:raise ValueError()
    lo,hi=0,255
    while lo<hi:
        mid=(lo+hi)//2
        if trial(mid)['rows']>=target:hi=mid
        else:lo=mid+1
    return dict(tolerance=lo,**trial(lo))
FIELD, METRIC, START, INCREASING = 'target', 'tolerance', 1, True

def solve(rows):
    if type(rows)!=list or not 1<=len(rows)<=16:
        raise ValueError
    events={}
    for row in rows:
        if type(row)!=list or len(row)!=3:
            raise ValueError
        low,cap,data=row
        if type(low)!=int or type(cap)!=int or cap<0:
            raise ValueError
        single(data)
        high=data[FIELD]
        if not START<=low<=high:
            raise ValueError
        def accepts(v):
            score=single(dict(data,**{FIELD:v}))[METRIC]
            return score is not None and score<=cap
        if not accepts(low if INCREASING else high):
            continue
        a,b=low,high
        while a<b:
            mid=(a+b+int(INCREASING))//2
            if INCREASING:
                if accepts(mid):a=mid
                else:b=mid-1
            else:
                if accepts(mid):b=mid
                else:a=mid+1
        left,right=(low,a) if INCREASING else (a,high)
        events[left]=events.get(left,0)+1
        events[right+1]=events.get(right+1,0)-1
    current=best=0
    ranges=[]
    points=sorted(events)
    for x,y in zip(points,points[1:]):
        current+=events[x]
        if current>best:
            best=current
            ranges=[]
        if current==best and best:
            if ranges and ranges[-1][1]==x-1:ranges[-1][1]=y-1
            else:ranges.append([x,y-1])
    return dict(count=best,ranges=ranges)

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
