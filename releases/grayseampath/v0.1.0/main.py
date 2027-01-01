# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data) is not dict or set(data)!={'left','right','overlap'}:
        raise ValueError
    left,right,k=data['left'],data['right'],data['overlap']
    for image in (left,right):
        if type(image) is not list or not 1<=len(image)<=1024 or type(k) is not int or k<1:
            raise ValueError
        for row in image:
            if type(row) is not list or not k<=len(row)<=2048 or len(row)!=len(image[0]) or any(type(x) is not int or not 0<=x<=255 for x in row):
                raise ValueError
    if len(left)!=len(right):
        raise ValueError
    costs=[0]*k
    parents=[]
    for a,b in zip(left,right):
        pred=[min(range(max(0,j-1),min(k,j+2)),key=costs.__getitem__) for j in range(k)]
        costs=[costs[p]+abs(a[j-k]-b[j]) for j,p in enumerate(pred)]
        parents.append(pred)
    j=min(range(k),key=costs.__getitem__)
    seam=[]
    for pred in reversed(parents):
        seam.append(j)
        j=pred[j]
    seam.reverse()
    return dict(cost=min(costs),seam=seam,pixels=[a[:len(a)-k+j]+b[j:] for a,b,j in zip(left,right,seam)])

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
