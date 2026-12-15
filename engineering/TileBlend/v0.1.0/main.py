# SPDX-License-Identifier: MIT
"""TileBlend | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
Reassemble overlapping grayscale image scanlines. Input [width, list of [zero-based offset, pixels]]. Overlaps use the mean. Uncovered pixels return null."""
import json,sys

def solve(x):

 w,t=x
 if type(w)!=int or not 0<w<=1000000 or type(t)!=list:raise ValueError
 totals=[0]*w; counts=[0]*w
 for start,row in t:
  if type(start)!=int or start<0 or type(row)!=list or not row or start+len(row)>w:raise ValueError
  for i,v in enumerate(row,start):
   if type(v)!=int or not 0<=v<=255:raise ValueError
   totals[i]+=v;counts[i]+=1
 return [s/n if n else None for s,n in zip(totals,counts)]

if __name__=='__main__':
 print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap',file=sys.stderr)
 try:print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
 except (KeyError,IndexError,ValueError,TypeError,OverflowError):sys.exit("Invalid input")
