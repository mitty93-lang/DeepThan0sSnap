"""PageFolio Reading Packet Studio: explicit local selected text handoff."""
import argparse,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from pathlib import Path
from stat import S_IFMT,S_IFREG
ROOT=Path(__file__).resolve().parent
UPSTREAM="bf2a05d15238d437a5b0f434f018390088200940c83c6205d8643a4b5a18ccdb"
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d:raise ValueError("duplicate JSON field")
  d[k]=v
 return d
def dec(b):return json.loads(b.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite JSON")))
def keys(x,fields):
 if type(x)is not dict or set(x)!=set(fields.split()):raise ValueError("unexpected fields")
def pin(x):
 if type(x)is not str or not re.fullmatch("[0-9a-f]{64}",x):raise ValueError("exact lowercase SHA-256 required")
 return x
def read(p,limit):
 p=Path(p)
 if p.is_symlink()or not p.is_file():raise ValueError("regular local file required")
 with p.open('rb')as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError("input too large")
 return b
def native():
 u=ROOT/'upstream';m=u/'SHA256SUMS';data=read(m,4096)
 if sha(data)!=UPSTREAM:raise ValueError("upstream manifest mismatch")
 for line in data.decode().splitlines():
  h,n=line.split('  ',1);q=u/n
  if any(p.is_symlink()for p in (u,q,q.parent))or sha(read(q,2_000_000))!=h:raise ValueError("upstream source mismatch")
 sys.path.insert(0,str(u))
 import layout
 return layout
def parent_record(path,expected):
 pin(expected);raw=read(path,64*1024*1024)
 if sha(raw)!=expected:raise ValueError("parent archive mismatch")
 with zipfile.ZipFile(io.BytesIO(raw))as z:
  infos=z.infolist()
  if sorted(i.filename for i in infos)!=['SHA256SUMS','evidence.json','review.html']or sum(i.file_size for i in infos)>128*1024*1024 or z.comment or any(S_IFMT(i.external_attr>>16)!=S_IFREG or i.flag_bits&1 or i.is_dir()for i in infos):raise ValueError("parent archive member mismatch")
  payload={k:z.read(k)for k in ('evidence.json','review.html')}
  check=''.join(f'{sha(v)}  {k}\n'for k,v in sorted(payload.items())).encode()
  if z.read('SHA256SUMS')!=check:raise ValueError("parent member digest mismatch")
  r=dec(payload['evidence.json'])
 keys(r,"schema documents sections notes inventory inventory_sha256")
 l=native()
 if r['schema']!=l.SCHEMA or payload['evidence.json']!=l.encoded(r)+b'\n':raise ValueError("parent canonical schema mismatch")
 actual=l.inventory_for(r)
 if r['inventory']!=actual or r['inventory_sha256']!=sha(l.encoded(actual)):raise ValueError("parent inventory mismatch")
 return r
def selected(pr,raw,parent_sha):
 req=dec(raw);keys(req,"title items");title=req['title'];items=req['items']
 if type(title)is not str or not 1<=len(title)<=100 or title.strip()!=title or not title.isprintable()or type(items)is not list or not 1<=len(items)<=32:raise ValueError("invalid packet title/selection count")
 out=[];seen=set()
 for x in items:
  keys(x,"doc section section_sha256 region region_sha256 start end")
  d=pin(x['doc']);sp=pin(x['section_sha256']);rp=pin(x['region_sha256']);n=x['section'];reg=x['region'];a=x['start'];b=x['end']
  if any(type(v)is not int for v in (n,reg,a,b))or not 1<=n<=20 or reg<1 or not 0<=a<b:raise ValueError("invalid selection ranges")
  s=[q for q in pr['sections']if q['doc']==d and q['section']==n and q['sha256']==sp]
  if len(s)!=1:raise ValueError("section provenance mismatch")
  rr=[q for q in s[0]['regions']if q['id']==reg and q['sha256']==rp]
  if len(rr)!=1 or b>len(rr[0]['words']):raise ValueError("region provenance/range mismatch")
  if any(k[:3]==(d,n,reg)and a<k[4]and k[3]<b for k in seen):raise ValueError("duplicate or overlapping selected range")
  seen.add((d,n,reg,a,b))
  words=rr[0]['words'][a:b];text=' '.join(w['text']for w in words)
  if len(text)>8000:raise ValueError("selected text limit")
  out.append(dict(x,title=s[0]['title'],kind=s[0]['kind'],label=s[0]['label'],channel=rr[0]['channel'],path=rr[0]['path'],text=text))
 return {'schema':'pagefolio.reading-packet.v1','credit':CREDIT,'title':title,'parent_sha256':parent_sha,'selection_sha256':sha(raw),'items':out,'notes_included':False}
def payload(parent_path,parent_pin,selection):
 pr=parent_record(parent_path,parent_pin);r=selected(pr,read(selection,64000),parent_pin);data=enc(r);es=lambda s:html.escape(str(s),quote=True)
 h=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+es(r['title'])+'</title><style>body{font:16px/1.6 system-ui;max-width:850px;margin:auto;padding:1rem}article{border:1px solid #bbb;border-radius:6px;padding:1rem;margin:1rem 0}small{overflow-wrap:anywhere}</style></head><body><main><h1>'+es(r['title'])+'</h1><p>'+es(CREDIT)+'</p><p>Explicit selected excerpt packet. Source notes and unselected words are not included.</p>']
 for x in r['items']:
  h.append('<article><h2>'+es(x['title'])+' — '+es(x['label'])+'</h2><p>'+es(x['text'])+'</p><small>Channel '+es(x['channel'])+' · region '+es(x['region'])+' · words '+es(x['start'])+'–'+es(x['end'])+' (end exclusive)<br>Source '+es(x['doc'])+'<br>Section '+es(x['section_sha256'])+'<br>Region '+es(x['region_sha256'])+'</small></article>')
 h.append('</main></body></html>');files={'packet.json':data,'reading.html':''.join(h).encode()}
 files['SHA256SUMS']=''.join(f'{sha(v)}  {k}\n'for k,v in sorted(files.items())).encode()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w')as z:
  for k,v in sorted(files.items()):
   zi=zipfile.ZipInfo(k,(2020,1,1,0,0,0));zi.create_system=3;zi.external_attr=0o100600<<16;z.writestr(zi,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return r,sha(data),buf.getvalue()
def write(path,raw):
 p=Path(path)
 if p.exists()or p.is_symlink()or not p.parent.is_dir():raise ValueError("fresh output path required")
 with tempfile.TemporaryDirectory(dir=p.parent)as t:
  q=Path(t)/'packet';q.write_bytes(raw);q.chmod(0o600);os.link(q,p)
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
 for name in ('preview','export','verify'):
  q=s.add_parser(name);q.add_argument('parent');q.add_argument('parent_sha256');q.add_argument('selection')
  if name=='export':q.add_argument('confirmation');q.add_argument('output')
  if name=='verify':q.add_argument('packet')
 a=p.parse_args()
 try:
  r,c,b=payload(a.parent,a.parent_sha256,a.selection)
  if a.action=='preview':out={'confirmation':c,'selected':r}
  else:
   if a.action=='export':
    if pin(a.confirmation)!=c:raise ValueError("selection confirmation mismatch")
    write(a.output,b)
   elif read(a.packet,2_000_000)!=b:raise ValueError("packet differs from original selected replay")
   out={'status':'verified','bytes':len(b),'sha256':sha(b),'items':len(r['items'])}
  print(json.dumps(out,indent=2,ensure_ascii=True));return 0
 except (ValueError,TypeError,KeyError,UnicodeError,OSError,ArithmeticError,RecursionError,zipfile.BadZipFile,RuntimeError)as exc:p.exit(2,"Held: "+ascii(str(exc))+'\n')
if __name__=='__main__':raise SystemExit(main())
