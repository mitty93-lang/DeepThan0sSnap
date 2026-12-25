import re,html,unicodedata
from . import captiondelivery
MAX_TIME=360000000
def fields(x,names):
 if not isinstance(x,dict) or set(x)!=set(names.split()):raise ValueError('unexpected fields')
def integer(x,a,b):
 if type(x) is not int or not a<=x<=b:raise ValueError('integer out of range')
 return x
def txt(x,maxlen):
 if not isinstance(x,str) or not x.strip() or len(x)>maxlen or any(unicodedata.category(c) in ('Cc','Cs','Cf') for c in x):raise ValueError('invalid printable text')
 return x
def cues(rs):
 if not isinstance(rs,list) or not 1<=len(rs)<=1000:raise ValueError('cue count must be 1..1000')
 seen=set()
 for x in rs:
  fields(x,'id start_ms end_ms lines')
  k=x['id']
  if not isinstance(k,str) or not re.fullmatch(r'cue-[1-9][0-9]{0,5}',k) or k in seen:raise ValueError('invalid or duplicate cue ID')
  seen.add(k);integer(x['start_ms'],0,MAX_TIME-2);integer(x['end_ms'],x['start_ms']+1,MAX_TIME-1)
  if not isinstance(x['lines'],list) or not 1<=len(x['lines'])<=2:raise ValueError('one or two caption lines required')
  for s in x['lines']:txt(s,400)
 return rs
def parse_vtt(raw):
 s=raw.decode('utf-8-sig').replace('\r\n','\n')
 if '\r' in s or not s.startswith('WEBVTT\n\n'):raise ValueError('plain WebVTT header required')
 out=[]
 for i,block in enumerate(re.split(r'\n{2,}',s[8:].strip('\n')),1):
  if not block:continue
  lines=block.split('\n')
  if lines[0].isdigit():lines=lines[1:]
  if len(lines)<2 or len(lines)>3:raise ValueError('plain timing and one/two caption lines required')
  m=captiondelivery.ARROW.fullmatch(lines[0])
  if not m or any('<' in t or '>' in t for t in lines[1:]):raise ValueError('markup, cue settings or invalid timing')
  a,b=[captiondelivery.gettime(m,k) for k in ('a','b')]
  out.append({'id':f'cue-{i}','start_ms':a,'end_ms':b,'lines':[html.unescape(t) for t in lines[1:]]})
 return cues(out)
