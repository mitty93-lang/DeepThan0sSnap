"""Notebook Review Workspace: selected narrative, local revisions, explicit reading handoff."""
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,html,json,os,re,sqlite3,sys,tempfile,zipfile
from contextlib import contextmanager
from pathlib import Path
root=Path(__file__).resolve().parent
for sub in ('notebookleaf','notebookscrub','docenvelope'):sys.path.insert(0,str(root/'upstream'/sub))
import notebookleaf,notebookscrub,docenvelope
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='notebook-review.v1'
PIN=re.compile('[a-f0-9]{64}')
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def parse(b):return json.loads(b,object_pairs_hook=notebookscrub.unique,parse_constant=notebookscrub.invalid_number)
def validpin(s):
 if not isinstance(s,str) or not PIN.fullmatch(s):raise ValueError('invalid SHA-256')
 return s
def ident(s):
 if not isinstance(s,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,47}',s) or s.casefold() in {'con','prn','aux','nul',*(f'{x}{n}' for x in ('com','lpt') for n in range(1,10))}:raise ValueError('invalid portable identifier')
 return s
def text(s,cap):
 if not isinstance(s,str) or not s.strip() or len(s)>cap or any(ord(x)<32 and x not in '\n\t\r' for x in s):raise ValueError('invalid text')
 return s
def item(s):
 if not isinstance(s,dict) or set(s)!={'id','text','sha256'}:raise ValueError('cell record')
 notebookleaf.k(s['id']);text(s['text'],50000);validpin(s['sha256'])
 if s['sha256']!=sha(s['text'].encode()):raise ValueError('cell digest mismatch')
def record(r):
 if not isinstance(r,dict) or set(r)!={'name','revision','title','source_sha256','cells'}:raise ValueError('revision fields')
 ident(r['name']);text(r['title'],120);validpin(r['source_sha256'])
 if type(r['revision']) is not int or not 1<=r['revision']<=256 or not isinstance(r['cells'],list) or not 1<=len(r['cells'])<=50:raise ValueError('revision bounds')
 for s in r['cells']:item(s)
 if len({x['id'] for x in r['cells']})!=len(r['cells']) or sum(len(x['text'].encode()) for x in r['cells'])>250000:raise ValueError('duplicate cells or size limit')
 return r
def collect(raw,pin,name,revision,title,ids):
 if sha(raw)!=validpin(pin):raise ValueError('wrong exact source digest')
 sanitized,receipt=notebookscrub.scrub(raw);doc=parse(sanitized)
 if type(doc['nbformat']) is not int or doc['nbformat']!=4 or len(doc['cells'])>3000 or not 1<=len(ids)<=50 or len(set(ids))!=len(ids):raise ValueError('unsupported notebook or cell selection')
 # The exact upstream reader enforces stable IDs, Markdown-only selection, and inert display.
 notebookleaf.reading_copy(doc,{'title':title,'cells':ids})
 cells={x['id']:x for x in doc['cells']}
 out=[]
 for k in ids:
  v=cells[k]['source'];v=''.join(v) if isinstance(v,list) else v
  out.append({'id':k,'text':v,'sha256':sha(v.encode())})
 return record({'name':name,'revision':revision,'title':title,'source_sha256':pin,'cells':out}),{k:receipt[k] for k in ('cells_retained','output_records_removed','attachments_removed','execution_counts_cleared','top_metadata_fields_removed','cell_metadata_fields_removed')}
def readfile(p,maxn=16<<20):
 p=Path(p)
 if not p.is_file() or p.is_symlink():raise ValueError('regular local input required')
 with p.open('rb') as f:b=f.read(maxn+1)
 if len(b)>maxn:raise ValueError('input exceeds bounds')
 return b
def create_db(path):
 p=Path(path);fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
 try:
  with sqlite3.connect(p) as c:
   c.executescript('CREATE TABLE revisions(name TEXT COLLATE NOCASE, rev INTEGER, body BLOB NOT NULL, pin TEXT NOT NULL, PRIMARY KEY(name,rev)); CREATE TABLE notes(id INTEGER PRIMARY KEY, name TEXT COLLATE NOCASE, rev INTEGER, cell TEXT, pin TEXT, body TEXT NOT NULL, FOREIGN KEY(name,rev) REFERENCES revisions(name,rev)); CREATE TABLE seal(id INTEGER PRIMARY KEY CHECK(id=1),schema TEXT NOT NULL,pin TEXT NOT NULL);')
   reseal(c)
 except Exception:p.unlink();raise
 return {'schema':SCHEMA}
def contents(c):
 revisions=[];notes=[];seen={};names={}
 for n,rev,body,pin in c.execute('SELECT name,rev,body,pin FROM revisions ORDER BY name,rev'):
  r=record(parse(body))
  if enc(r)!=body or sha(body)!=pin or r['name']!=n or r['revision']!=rev or names.setdefault(n.casefold(),n)!=n or rev!=1+sum(x['name']==n for x in revisions):raise ValueError('revision integrity mismatch')
  revisions.append(r);seen[n,rev]={x['id']:x for x in r['cells']}
  if len(revisions)>256:raise ValueError('revision history limit')
 for i,n,rev,cell,pin,body in c.execute('SELECT id,name,rev,cell,pin,body FROM notes ORDER BY id'):
  text(body,2000);validpin(pin)
  if i!=len(notes)+1 or (n,rev) not in seen or cell not in seen[n,rev] or seen[n,rev][cell]['sha256']!=pin:raise ValueError('note integrity mismatch')
  notes.append({'id':i,'name':n,'revision':rev,'cell':cell,'cell_sha256':pin,'text':body})
  if len(notes)>2048:raise ValueError('note history limit')
 if c.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('orphan record')
 return {'schema':SCHEMA,'revisions':revisions,'notes':notes}
def reseal(c):
 p=sha(enc(contents(c)));c.execute('INSERT OR REPLACE INTO seal VALUES(1,?,?)',(SCHEMA,p));return p
@contextmanager
def db(path,write=False):
 p=Path(path)
 if not p.is_file() or p.is_symlink():raise ValueError('initialize a new workspace')
 c=sqlite3.connect(p,timeout=2,isolation_level=None)
 try:
  c.execute('PRAGMA foreign_keys=ON');c.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
  state=contents(c);rows=c.execute('SELECT id,schema,pin FROM seal').fetchall()
  if rows!=[(1,SCHEMA,sha(enc(state)))]:raise ValueError('workspace inventory mismatch')
  yield c,state
  c.commit()
 except BaseException:c.rollback();raise
 finally:c.close()
def ingest(path,name,rev,title,src,pin,ids):
 r,receipt=collect(readfile(src),pin,name,rev,title,ids)
 with db(path,True) as (c,s):
  current=[x for x in s['revisions'] if x['name'].casefold()==name.casefold()]
  if len(s['revisions'])>=256 or any(x['name']!=name for x in current) or rev!=len(current)+1:raise ValueError('expected next contiguous revision or case collision')
  c.execute('INSERT INTO revisions VALUES(?,?,?,?)',(name,rev,enc(r),sha(enc(r))));reseal(c)
 return {'name':name,'revision':rev,'revision_sha256':sha(enc(r)),'cells':len(r['cells']),'removal_counts':receipt}
def find(s,name,rev=None):
 rs=[r for r in s['revisions'] if r['name']==name and (rev is None or r['revision']==rev)]
 if not rs:raise ValueError('revision unavailable')
 return rs[-1]
def diff(a,b):
 old={x['id']:(i,x['sha256']) for i,x in enumerate(a['cells'])};new={x['id']:(i,x['sha256']) for i,x in enumerate(b['cells'])}
 result=[]
 for k in sorted(set(old)|set(new)):
  if k not in old:kind=['added']
  elif k not in new:kind=['removed']
  else:kind=(['changed'] if old[k][1]!=new[k][1] else [])+(['moved'] if old[k][0]!=new[k][0] else []) or ['unchanged']
  result.append({'cell':k,'changes':kind,'before_index':old[k][0] if k in old else None,'after_index':new[k][0] if k in new else None})
 return result
def annotate(path,name,rev,cell,pin,body):
 with db(path,True) as (c,s):
  r=find(s,name,rev);found=[x for x in r['cells'] if x['id']==cell and x['sha256']==pin]
  if len(found)!=1 or len(s['notes'])>=2048:raise ValueError('note cell binding or count')
  text(body,2000);n=c.execute('INSERT INTO notes(name,rev,cell,pin,body) VALUES(?,?,?,?,?)',(name,rev,cell,pin,body)).lastrowid;reseal(c)
 return {'note':n,'cell_sha256':pin}
def plan(s,selection):
 if not isinstance(selection,list) or not 1<=len(selection)<=16:raise ValueError('select at most 16 notebook revisions')
 rs=[];used=set()
 for x in selection:
  if not isinstance(x,dict) or set(x)!={'name','revision','cells','include_notes'} or type(x['revision']) is not int or type(x['include_notes']) is not bool or not isinstance(x['cells'],list) or not 1<=len(x['cells'])<=50 or len(set(x['cells']))!=len(x['cells']):raise ValueError('selection fields')
  r=find(s,ident(x['name']),x['revision']);k=(r['name'].casefold(),r['revision'])
  if k in used:raise ValueError('duplicate revision selection')
  used.add(k);by={v['id']:v for v in r['cells']}
  if any(i not in by for i in x['cells']):raise ValueError('cell not retained')
  cells=[by[i] for i in x['cells']]
  ns=[n for n in s['notes'] if x['include_notes'] and n['name']==r['name'] and n['revision']==r['revision'] and n['cell'] in x['cells']]
  rs.append({'name':r['name'],'revision':r['revision'],'title':r['title'],'source_sha256':r['source_sha256'],'revision_sha256':sha(enc(r)),'cells':cells,'notes':ns})
 body={'schema':SCHEMA+'.handoff','documents':rs}
 if len(enc(body))>3<<20:raise ValueError('handoff size limit')
 return body
def reading(d):
 rec={k:d[k] for k in ('name','revision','title','source_sha256','cells')};record(rec)
 note={'nbformat':4,'cells':[{'cell_type':'markdown','id':x['id'],'source':x['text']} for x in d['cells']]}
 return notebookleaf.reading_copy(note,{'title':d['title'],'cells':[x['id'] for x in d['cells']]}).encode()
def handoff(path,selection,confirm,out):
 with db(path) as(c,s):body=plan(s,selection)
 if validpin(confirm)!=sha(enc(body)):raise ValueError('handoff selection or notes changed')
 out=Path(out)
 with tempfile.TemporaryDirectory(dir=out.parent) as td:
  t=Path(td);(t/'reading').mkdir()
  (t/'MANIFEST.json').write_bytes(enc(body));names=['MANIFEST.json']
  for d in body['documents']:
   n=f"reading/{d['name']}-r{d['revision']}.html";(t/n).write_bytes(reading(d));names.append(n)
  (t/'spec.json').write_bytes(enc(names));stage=t/'handoff.zip'
  docenvelope.create(t,t/'spec.json',stage)
  b=stage.read_bytes();verify_archive(stage,sha(b));os.link(stage,out)
 return {'bytes':len(b),'sha256':sha(b),'documents':len(body['documents']),'confirmation':confirm}
def verify_archive(path,pin):
 raw=readfile(path,32<<20)
 if sha(raw)!=validpin(pin):raise ValueError('archive digest mismatch')
 # Verify exact archive bytes from private staging to avoid a second source-read race.
 with tempfile.TemporaryDirectory() as td:
  p=Path(td)/'archive.zip';p.write_bytes(raw);receipt=docenvelope.verify(p)
  with zipfile.ZipFile(p) as z:
   b=z.read('documents/MANIFEST.json')
   if len(b)>3<<20:raise ValueError('handoff manifest size limit')
   m=parse(b)
   if not isinstance(m,dict) or set(m)!={'schema','documents'} or m['schema']!=SCHEMA+'.handoff' or enc(m)!=b or not isinstance(m['documents'],list) or not 1<=len(m['documents'])<=16:raise ValueError('handoff schema')
   expected={'MANIFEST.json'};global_note_ids=set();canonical_names={}
   for d in m['documents']:
    if not isinstance(d,dict) or set(d)!={'name','revision','title','source_sha256','revision_sha256','cells','notes'}:raise ValueError('handoff document fields')
    validpin(d['revision_sha256']);name=ident(d['name'])
    if canonical_names.setdefault(name.casefold(),name)!=name:raise ValueError('case-colliding notebook names')
    member=f"reading/{name}-r{d['revision']}.html"
    if member.casefold() in {n.casefold() for n in expected}:raise ValueError('duplicate document selection')
    expected.add(member)
    if reading(d)!=z.read('documents/'+member):raise ValueError('reading copy differs from receipt')
    if not isinstance(d['notes'],list) or len(d['notes'])>2048-len(global_note_ids):raise ValueError('notes invalid or total note limit')
    cells={x['id']:x['sha256'] for x in d['cells']};last_id=0
    for n in d['notes']:
     if not isinstance(n,dict) or set(n)!={'id','name','revision','cell','cell_sha256','text'} or type(n['id']) is not int or not 1<=n['id']<=2048 or n['id']<=last_id or n['id'] in global_note_ids or n['name']!=d['name'] or type(n['revision']) is not int or n['revision']!=d['revision'] or n['cell'] not in cells or n['cell_sha256']!=cells[n['cell']]:raise ValueError('note binding')
     global_note_ids.add(n['id']);last_id=n['id'];text(n['text'],2000)
   if expected!={x['path'] for x in receipt['documents']}:raise ValueError('unexpected handoff file')
 return {'status':'verified','sha256':pin,'documents':len(m['documents']),'confirmation':sha(enc(m))}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True);q=p.add_subparsers(dest='cmd',required=True)
 q.add_parser('init');q.add_parser('list');q.add_parser('verify')
 x=q.add_parser('add');x.add_argument('name');x.add_argument('revision',type=int);x.add_argument('title');x.add_argument('notebook');x.add_argument('pin');x.add_argument('cells',nargs='+')
 x=q.add_parser('read');x.add_argument('name');x.add_argument('revision',type=int)
 x=q.add_parser('compare');x.add_argument('name');x.add_argument('first',type=int);x.add_argument('second',type=int)
 x=q.add_parser('search');x.add_argument('phrase')
 x=q.add_parser('note');x.add_argument('name');x.add_argument('revision',type=int);x.add_argument('cell');x.add_argument('pin');x.add_argument('text')
 x=q.add_parser('preview');x.add_argument('selection')
 x=q.add_parser('export');x.add_argument('selection');x.add_argument('confirmation');x.add_argument('output')
 x=q.add_parser('verify-export');x.add_argument('archive');x.add_argument('pin')
 a=p.parse_args();print(CREDIT,file=sys.stderr)
 try:
  if a.cmd=='init':r=create_db(a.db)
  elif a.cmd=='add':r=ingest(a.db,a.name,a.revision,a.title,a.notebook,a.pin,a.cells)
  elif a.cmd=='note':r=annotate(a.db,a.name,a.revision,a.cell,a.pin,a.text)
  elif a.cmd=='export':r=handoff(a.db,parse(readfile(a.selection,100000)),a.confirmation,a.output)
  elif a.cmd=='verify-export':r=verify_archive(a.archive,a.pin)
  else:
   with db(a.db) as(c,s):
    if a.cmd=='list':r=[{k:v for k,v in x.items() if k!='cells'}|{'cells':len(x['cells']),'revision_sha256':sha(enc(x))} for x in s['revisions']]
    elif a.cmd=='read':r=find(s,a.name,a.revision)
    elif a.cmd=='compare':r=diff(find(s,a.name,a.first),find(s,a.name,a.second))
    elif a.cmd=='search':
     needle=text(a.phrase,160).casefold();names=sorted({x['name'] for x in s['revisions']});r=[{'name':n,'revision':x['revision'],'cell':c['id'],'cell_sha256':c['sha256'],'text':c['text']} for n in names for x in [find(s,n)] for c in x['cells'] if needle in c['text'].casefold()]
    elif a.cmd=='preview':
     body=plan(s,parse(readfile(a.selection,100000)));r={'confirmation':sha(enc(body)),'preview':body}
    else:r={'status':'verified','revisions':len(s['revisions']),'notes':len(s['notes']),'inventory_sha256':sha(enc(s))}
  print(json.dumps(r,ensure_ascii=True,indent=2,allow_nan=False))
 except Exception as exc:p.exit(2,ascii(str(exc))+'\n')
if __name__=='__main__':main()
