"""Caption Review Studio: offline caption editing, review and exact delivery."""
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,html,io,json,os,re,sqlite3,stat,sys,tempfile,unicodedata,zipfile
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
R=Path(__file__).resolve().parent
for sub in ('cueforge','captiondelivery'):sys.path.insert(0,str(R/'upstream'/sub))
import cueforge,captiondelivery
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='caption-review.v1';MAX=8<<20;MAX_TIME=360000000
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def parse(b,decimal=False):return json.loads(b,object_pairs_hook=captiondelivery.pairs,parse_float=Decimal if decimal else float,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite token')))
def read(p,limit=MAX):
 p=Path(p)
 if not p.is_file() or p.is_symlink():raise ValueError('regular file required')
 with p.open('rb') as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError('input exceeds size')
 return b
def pin(x):
 if not isinstance(x,str) or not re.fullmatch('[a-f0-9]{64}',x):raise ValueError('invalid SHA-256')
 return x
def fields(x,names):
 if not isinstance(x,dict) or set(x)!=set(names.split()):raise ValueError('unexpected fields')
def integer(x,a,b):
 if type(x) is not int or not a<=x<=b:raise ValueError('integer out of range')
 return x
def txt(x,maxlen):
 if not isinstance(x,str) or not x.strip() or len(x)>maxlen or any(unicodedata.category(c) in ('Cc','Cs','Cf') for c in x):raise ValueError('invalid printable text')
 return x
def policy(p):
 fields(p,'extent_ms min_duration_ms max_duration_ms max_chars_per_second max_chars_per_line')
 integer(p['extent_ms'],1,MAX_TIME-1);integer(p['min_duration_ms'],1,30000);integer(p['max_duration_ms'],p['min_duration_ms'],60000);integer(p['max_chars_per_second'],1,1000);integer(p['max_chars_per_line'],1,400)
 return p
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
def make_source(kind,raw):
 if kind=='vtt':return parse_vtt(raw)
 if kind=='words':
  result,_=cueforge.render(parse(raw,True));return parse_vtt(result.encode())
 raise ValueError('unsupported source kind')
def audit(p,rows):
 policy(p);cues(rows);out=[];prev=0
 for x in rows:
  a,b=x['start_ms'],x['end_ms'];t=b-a;c=sum(map(len,x['lines']));flags=[]
  if a<prev:flags.append('overlap_or_out_of_order')
  if b>p['extent_ms']:flags.append('past_declared_extent')
  if t<p['min_duration_ms']:flags.append('too_short')
  if t>p['max_duration_ms']:flags.append('too_long')
  if c*1000>p['max_chars_per_second']*t:flags.append('reading_rate')
  if max(map(len,x['lines']))>p['max_chars_per_line']:flags.append('line_length')
  out.append({'id':x['id'],'duration_ms':t,'characters':c,'flags':flags});prev=max(prev,b)
 return {'ready':all(not x['flags'] for x in out),'cues':out}
def state(c):
 row=c.execute('SELECT header,pin FROM meta').fetchall()
 if len(row)!=1:raise ValueError('workspace metadata missing')
 b,p=row[0];h=parse(b)
 if enc(h)!=b or sha(b)!=p:raise ValueError('workspace header pin mismatch')
 fields(h,'schema title source_kind source_sha256 policy')
 if h['schema']!=SCHEMA or h['source_kind'] not in ('words','vtt'):raise ValueError('workspace schema')
 txt(h['title'],120);pin(h['source_sha256']);policy(h['policy'])
 revisions=[];prior=None
 for n,b,p in c.execute('SELECT number,body,pin FROM revisions ORDER BY number'):
  r=parse(b);fields(r,'revision parent_sha256 cues')
  if enc(r)!=b or sha(b)!=p or type(r['revision']) is not int or n!=r['revision'] or n!=len(revisions)+1 or r['parent_sha256']!=prior:raise ValueError('revision chain integrity')
  cues(r['cues']);revisions.append(dict(r,sha256=p));prior=p
 if not 1<=len(revisions)<=128:raise ValueError('revision count')
 return {'header':h,'revisions':revisions}
def seal(c):
 s=state(c);p=sha(enc(s));c.execute('INSERT OR REPLACE INTO inventory VALUES(1,?)',(p,));return p
@contextmanager
def db(path,write=False):
 p=Path(path)
 if not p.is_file() or p.is_symlink():raise ValueError('initialize new workspace')
 c=sqlite3.connect(p,timeout=2,isolation_level=None)
 try:
  c.execute('BEGIN IMMEDIATE' if write else 'BEGIN');s=state(c)
  if c.execute('SELECT id,pin FROM inventory').fetchall()!=[(1,sha(enc(s)))]:raise ValueError('inventory mismatch')
  yield c,s;c.commit()
 except BaseException:c.rollback();raise
 finally:c.close()
def init(path,title,source,kind,sourcepin,p):
 raw=read(source,2<<20)
 if sha(raw)!=pin(sourcepin):raise ValueError('source SHA mismatch')
 h={'schema':SCHEMA,'title':txt(title,120),'source_kind':kind,'source_sha256':sourcepin,'policy':policy(p)};r={'revision':1,'parent_sha256':None,'cues':make_source(kind,raw)}
 path=Path(path);fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
 try:
  with sqlite3.connect(path) as c:
   c.executescript('CREATE TABLE meta(header BLOB,pin TEXT); CREATE TABLE revisions(number INTEGER PRIMARY KEY,body BLOB NOT NULL,pin TEXT NOT NULL); CREATE TABLE inventory(id INTEGER PRIMARY KEY CHECK(id=1),pin TEXT NOT NULL);')
   c.execute('INSERT INTO meta VALUES (?,?)',(enc(h),sha(enc(h))));c.execute('INSERT INTO revisions VALUES(?,?,?)',(1,enc(r),sha(enc(r))));seal(c)
 except Exception:path.unlink();raise
 return {'revision':1,'revision_sha256':sha(enc(r)),'audit':audit(p,r['cues'])}
def preview(s,edit):
 fields(edit,'base_revision base_sha256 cues');current=s['revisions'][-1]
 if type(edit['base_revision']) is not int or edit['base_revision']!=current['revision'] or pin(edit['base_sha256'])!=current['sha256']:raise ValueError('stale or mismatched base')
 if current['revision']>=128:raise ValueError('revision limit')
 r={'revision':current['revision']+1,'parent_sha256':current['sha256'],'cues':cues(edit['cues'])}
 body={'header':s['header'],'revision':r,'audit':audit(s['header']['policy'],r['cues'])}
 return {'preview':body,'confirmation':sha(enc(body))}
def approve(path,edit,confirmation):
 with db(path,True) as(c,s):
  p=preview(s,edit)
  if pin(confirmation)!=p['confirmation']:raise ValueError('approval does not bind current preview')
  r=p['preview']['revision'];c.execute('INSERT INTO revisions VALUES(?,?,?)',(r['revision'],enc(r),sha(enc(r))));seal(c)
 return {'revision':r['revision'],'revision_sha256':sha(enc(r)),'audit':p['preview']['audit']}
def delivery(s):
 current=s['revisions'][-1];result=audit(s['header']['policy'],current['cues'])
 body={'schema':SCHEMA+'.delivery','header':s['header'],'revision':current,'audit':result}
 return {'delivery':body,'confirmation':sha(enc(body))}
def outputs(body):
 h=body['header'];r=body['revision'];a=audit(h['policy'],r['cues'])
 if not a['ready']:raise ValueError('caption quality holds')
 v=['WEBVTT',''];srt=[]
 for i,x in enumerate(r['cues'],1):
  a,b=[cueforge.timestamp(x[k]) for k in ('start_ms','end_ms')]
  v.extend([str(i),f'{a} --> {b}',*[cueforge.escape(t) for t in x['lines']],''])
  # SRT receives escaped literal text, preserving angle brackets as entities without active markup.
  srt.extend([str(i),f'{a.replace(".",",")} --> {b.replace(".",",")}',*[cueforge.escape(t) for t in x['lines']],''])
 return {'receipt.json':enc(body),'captions.vtt':('\n'.join(v)+'\n').encode(),'captions.srt':('\n'.join(srt)+'\n').encode()}
def make_zip(payload):
 data=dict(payload);data['SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(payload.items())).encode()
 o=io.BytesIO()
 with zipfile.ZipFile(o,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for n,b in sorted(data.items()):
   i=zipfile.ZipInfo(n,(2026,12,24,0,0,0));i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return o.getvalue()
def verify_archive(path,expected):
 raw=read(path)
 if sha(raw)!=pin(expected):raise ValueError('archive hash mismatch')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist()
  if sorted(x.filename for x in infos)!=['SHA256SUMS','captions.srt','captions.vtt','receipt.json'] or sum(x.file_size for x in infos)>16<<20:raise ValueError('archive members or size mismatch')
  if z.comment or any(x.is_dir() or x.flag_bits&1 or stat.S_IFMT(x.external_attr>>16)!=stat.S_IFREG or x.compress_type!=zipfile.ZIP_DEFLATED or x.comment or x.extra for x in infos):raise ValueError('archive must contain regular unencrypted canonical text files only')
  body=parse(z.read('receipt.json'));fields(body,'schema header revision audit')
  if body['schema']!=SCHEMA+'.delivery':raise ValueError('receipt schema')
  h=body['header'];fields(h,'schema title source_kind source_sha256 policy')
  if h['schema']!=SCHEMA or h['source_kind'] not in ('words','vtt'):raise ValueError('receipt source')
  txt(h['title'],120);pin(h['source_sha256']);policy(h['policy'])
  r=body['revision'];fields(r,'revision parent_sha256 cues sha256');integer(r['revision'],1,128);cues(r['cues']);pin(r['sha256'])
  if (r['revision']==1 and r['parent_sha256'] is not None) or (r['revision']>1 and pin(r['parent_sha256'])==r['sha256']):raise ValueError('receipt parent')
  if sha(enc({k:v for k,v in r.items() if k!='sha256'}))!=r['sha256'] or enc(body['audit'])!=enc(audit(h['policy'],r['cues'])):raise ValueError('revision or audit mismatch')
  payload=outputs(body)
  if raw!=make_zip(payload):raise ValueError('noncanonical archive transport or altered delivery')
 return {'status':'verified','sha256':expected,'revision':r['revision'],'cues':len(r['cues'])}
def export(path,confirmation,out):
 with db(path) as(c,s):d=delivery(s)
 if d['confirmation']!=pin(confirmation):raise ValueError('delivery confirmation mismatch or stale revision')
 raw=make_zip(outputs(d['delivery']));out=Path(out)
 with tempfile.TemporaryDirectory(dir=out.parent) as td:
  p=Path(td)/'delivery.zip';p.write_bytes(raw);verify_archive(p,sha(raw));os.link(p,out)
 return {'bytes':len(raw),'sha256':sha(raw),'revision':d['delivery']['revision']['revision']}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True);q=p.add_subparsers(dest='cmd',required=True)
 x=q.add_parser('init');x.add_argument('title');x.add_argument('kind',choices=['vtt','words']);x.add_argument('source');x.add_argument('pin');x.add_argument('policy')
 q.add_parser('read');q.add_parser('history');q.add_parser('delivery-preview');q.add_parser('verify')
 x=q.add_parser('preview');x.add_argument('edit')
 x=q.add_parser('approve');x.add_argument('edit');x.add_argument('confirmation')
 x=q.add_parser('export');x.add_argument('confirmation');x.add_argument('output')
 x=q.add_parser('verify-export');x.add_argument('archive');x.add_argument('pin')
 a=p.parse_args();print(CREDIT,file=sys.stderr)
 try:
  if a.cmd=='init':r=init(a.db,a.title,a.source,a.kind,a.pin,parse(read(a.policy,65536)))
  elif a.cmd=='approve':r=approve(a.db,parse(read(a.edit)),a.confirmation)
  elif a.cmd=='export':r=export(a.db,a.confirmation,a.output)
  elif a.cmd=='verify-export':r=verify_archive(a.archive,a.pin)
  else:
   with db(a.db) as(c,s):
    if a.cmd=='read':r={'header':s['header'],'current':s['revisions'][-1],'audit':audit(s['header']['policy'],s['revisions'][-1]['cues'])}
    elif a.cmd=='history':r=[{'revision':x['revision'],'sha256':x['sha256'],'parent_sha256':x['parent_sha256'],'ready':audit(s['header']['policy'],x['cues'])['ready']} for x in s['revisions']]
    elif a.cmd=='preview':r=preview(s,parse(read(a.edit)))
    elif a.cmd=='delivery-preview':r=delivery(s)
    else:r={'status':'verified','revisions':len(s['revisions']),'inventory_sha256':sha(enc(s))}
  print(json.dumps(r,ensure_ascii=True,indent=2))
 except Exception as e:p.exit(2,ascii(str(e))+'\n')
if __name__=='__main__':main()
