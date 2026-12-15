"""Offline question-to-source quotation from bounded local documents."""
import argparse, csv, io, hashlib, json, os, re, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path
STOP=set('was were be a an or the is are do does it my how what where when on in of to can i much for at'.split())
ALIASES={'millimeters':'millimeter','meters':'meter','pascals':'pascal','hectopascals':'hectopascal','millibars':'millibar','open':'opening','opens':'opening','saturdays':'saturday','yearly':'annual','cost':'fee','collect':'pickup','charge':'fee'}
STOP.update(('many','per'))
def tokens(s):
    return {ALIASES.get(w,w) for w in re.findall(r'[a-z0-9]+',s.lower()) if w not in STOP}
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,n):
    with p.open('rb') as f:b=f.read(n+1)
    if len(b)>n:raise ValueError('input exceeds file size limit')
    return b
class Definitions(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.field=None;self.key=None;self.rows=[];self.block=0
    def handle_starttag(self,tag,attrs):
        if tag in {'script','style','template'}:self.block+=1
        if not self.block and tag in {'dt','dd'}:self.field=(tag,self.getpos()[0],[])
    def handle_data(self,data):
        if not self.block and self.field:self.field[2].append(data)
    def handle_endtag(self,tag):
        if tag in {'script','style','template'} and self.block:self.block-=1
        if not self.block and self.field and self.field[0]==tag:
            _,line,parts=self.field;v=' '.join(''.join(parts).split());self.field=None
            if tag=='dt':self.key=v
            elif self.key and v:self.rows.append((line,self.key,v));self.key=None
def passages(name,text):
    if Path(name).suffix.lower()=='.csv':
        reader=csv.reader(io.StringIO(text,newline=''),strict=True)
        try:
            if next(reader,None)!=['subject','value']:raise ValueError('CSV header must be subject,value')
            rows=[]
            while True:
                line=reader.line_num+1
                row=next(reader,None)
                if row is None:break
                if len(row)!=2 or not all(x.strip() for x in row):raise ValueError(f'invalid CSV evidence row at line {line}')
                rows.append((line,row[0].strip(),row[1].strip()))
            return rows
        except csv.Error as e:raise ValueError('malformed CSV evidence') from e
    if Path(name).suffix.lower()=='.html':
        p=Definitions();p.feed(text);p.close();return p.rows
    rows=[];fence=False
    for i,l in enumerate(text.splitlines(),1):
        if l.strip().startswith(('~~~','```')):fence=not fence;continue
        if fence:continue
        k,sep,v=re.sub(r'^\s*(?:[-*+]\s+)?','',l).partition(':')
        if sep and 0<len(k)<120 and v.strip() and not k.lstrip().startswith('#'):rows.append((i,k.strip(),v.strip()))
    return rows
def snapshot(files):
    s={}
    for f in files:
        if f.name in s or f.suffix.lower() not in {'.txt','.md','.html','.csv'}:raise ValueError('unique TXT, Markdown, HTML or CSV files required')
        text=read(f,20_000).decode();passages(f.name,text);s[f.name]=text
    return s
def digest(s):return sha(enc(s))
def load(p):
    e=json.loads(read(p,4_500_000));s=e['snapshot'];d=s['documents']
    if e['sha256']!=digest(s) or s['version']!=2 or not isinstance(d,dict) or len(d)>32:raise ValueError('invalid snapshot integrity or layout')
    if any(Path(k).name!=k or not isinstance(v,str) or len(v.encode())>20_000 for k,v in d.items()):raise ValueError('invalid source records')
    return s
def write_once(p,data):
    # Publish complete bytes atomically without replacing an existing path.
    f=tempfile.NamedTemporaryFile(dir=p.parent,prefix='.citeharbor-',delete=False)
    temp=Path(f.name)
    try:
        with f:
            f.write(data);f.flush();os.fsync(f.fileno())
        os.link(temp,p)
    finally:temp.unlink(missing_ok=True)
def save(p,d,parent):
    if len(d)>32:raise ValueError('32 documents maximum')
    s=dict(version=2,documents=d,parent=parent)
    write_once(p,enc(dict(snapshot=s,sha256=digest(s))))
def ask(s,q):
    if not 0<len(q)<=300:raise ValueError('question length out of range')
    query=tokens(q); ranked=[]
    for n,text in sorted(s['documents'].items()):
        for line,label,quote in passages(n,text):
            want=tokens(label); overlap=len(want&query)
            if len(query)>=2 and overlap>=2 and overlap==len(query):
                ranked.append((overlap/len(want),tuple(sorted(want)),dict(source=n,line=line,label=label,quote=quote,source_sha256=sha(text.encode()))))
    if not ranked:return dict(status='no_evidence',answer=None,citations=[])
    ranked.sort(key=lambda row:-row[0]); keys={key for _,key,_ in ranked}
    refs=[r for _,key,r in ranked if key in keys]
    variants={r['quote'] for r in refs}
    if len(keys)!=1:return dict(status='ambiguous_question',answer=None,citations=refs)
    return dict(status='grounded' if len(variants)==1 else 'conflicting_evidence',answer=next(iter(variants)) if len(variants)==1 else None,citations=refs)
def main():
    p=argparse.ArgumentParser(description=__doc__);cmd=p.add_subparsers(dest='command',required=True)
    for name in ['build','update','restore','verify','ask']:
        a=cmd.add_parser(name)
        if name in ('update','restore','verify','ask'):a.add_argument('index',type=Path)
        if name in ('build','update','restore'):a.add_argument('output',type=Path)
        if name in ('build','update'):a.add_argument('files',nargs='*',type=Path)
        if name=='update':a.add_argument('--delete',action='append',default=[])
        if name=='ask':a.add_argument('question')
    a=p.parse_args()
    if a.command=='build':save(a.output,snapshot(a.files),None);return
    s=load(a.index)
    if a.command=='ask':print(enc(ask(s,a.question)).decode())
    elif a.command=='verify':print(digest(s))
    elif a.command=='restore':
        b=enc(dict(snapshot=s,sha256=digest(s)))
        write_once(a.output,b)
    else:
        d=dict(s['documents'])
        for n in a.delete:
            if n not in d:raise ValueError('unknown source for deletion')
            del d[n]
        save(a.output,{**d,**snapshot(a.files)},digest(s))
if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError,RecursionError) as e:print(f'CiteHarbor: {e}',file=sys.stderr);raise SystemExit(2)
