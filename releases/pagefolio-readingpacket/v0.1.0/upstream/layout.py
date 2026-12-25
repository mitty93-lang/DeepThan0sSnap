"""PageFolio Layout 0.4: offline structured evidence review."""
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,csv,html,io,json,math,os,posixpath,re,sqlite3,subprocess,sys,zipfile
from collections import OrderedDict
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent/'legacy'))
from folio import run
import office
CREDIT='Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'
SCHEMA='pagefolio.layout.v2';MAX=8*1024*1024;MAX_REGIONS=5000;MAX_WORDS=40000
W,P,A,R=office.W,office.P,office.A,office.R
def digest(b):return sha256(b).hexdigest()
def encoded(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def box(x):
    if x is None:return None
    if len(x)!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) and -0.001<=v<=1.001 for v in x) or x[0]>x[2] or x[1]>x[3]:raise ValueError('invalid region bounds')
    return [round(max(0,min(1,v)),8) for v in x]
def word(t,b=None,c=None):
    if not isinstance(t,str) or not t or len(t)>1000:raise ValueError('word out of bounds')
    if c is not None and (not math.isfinite(c) or not 0<=c<=100):raise ValueError('invalid OCR confidence')
    return {'text':t,'box':box(b),'confidence':c}
def region(channel,path,words,kind='line',bounds=None):
    if not words:return None
    boxes=[x['box'] for x in words if x['box'] is not None]
    if bounds is None and boxes:bounds=[min(x[0] for x in boxes),min(x[1] for x in boxes),max(x[2] for x in boxes),max(x[3] for x in boxes)]
    return {'channel':channel,'path':path,'kind':kind,'box':box(bounds),'words':words}
def plain_words(s,b=None):return [word(x,b) for x in s.split()]
def ocr_regions(png):
    with Image.open(io.BytesIO(png)) as im:w,h=im.size
    out=run(['tesseract','stdin','stdout','-l','eng','--psm','3','tsv'],png)
    groups=OrderedDict()
    for x in csv.DictReader(io.StringIO(out.decode()),delimiter='\t'):
        if x['level']!='5' or not x['text'].strip():continue
        l,t,bw,bh=map(int,(x['left'],x['top'],x['width'],x['height']))
        key=tuple(int(x[k]) for k in ('block_num','par_num','line_num'))
        groups.setdefault(key,[]).append(word(x['text'],[l/w,t/h,(l+bw)/w,(t+bh)/h],float(x['conf'])))
    return [region('ocr',f'block/{b}/paragraph/{p}/line/{l}',ws) for (b,p,l),ws in groups.items()]
def pdf_sections(raw):
    info=run(['pdfinfo','-'],raw).decode()
    m=re.search(r'^Pages:\s+(\d+)',info,re.M)
    if not m or not 1<=int(m[1])<=20:raise ValueError('PDF page limit')
    root=ET.fromstring(run(['pdftotext','-bbox-layout','-','-'],raw))
    pages=root.findall('.//{*}page')
    if len(pages)!=int(m[1]):raise ValueError('PDF parser page mismatch')
    result=[]
    for i,page in enumerate(pages,1):
        w,h=float(page.attrib['width']),float(page.attrib['height'])
        if not (math.isfinite(w) and math.isfinite(h) and w>0 and h>0):raise ValueError('invalid PDF dimensions')
        regions=[]
        for f,flow in enumerate(page.findall('{*}flow'),1):
            for b,block in enumerate(flow.findall('{*}block'),1):
                for l,line in enumerate(block.findall('{*}line'),1):
                    ws=[word(''.join(x.itertext()),[float(x.attrib[k])/d for k,d in zip(('xMin','yMin','xMax','yMax'),(w,h,w,h))]) for x in line.findall('{*}word')]
                    if ws:regions.append(region('embedded',f'flow/{f}/block/{b}/line/{l}',ws))
        png=run(['pdftoppm','-f',str(i),'-l',str(i),'-scale-to','1800','-singlefile','-png','-'],raw)
        regions+=ocr_regions(png)
        result.append({'section':i,'label':f'PDF page {i}','unit':'page','regions':regions})
    return 'pdf',result
def office_sections(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)>512 or sum(e.file_size for e in entries)>20*1024*1024:raise ValueError("Office archive bounds")
        if len({e.filename.casefold() for e in entries})!=len(entries):raise ValueError('case-colliding Office names')
        for e in entries:
            if e.filename.endswith(('.xml','.rels')):
                if e.file_size>4*1024*1024:raise ValueError('Office XML limit')
                data=z.read(e.filename)
                # UTF-8 only: prevents alternate-encoding DTD bypass of prior parser's byte checks.
                txt=data.decode('utf-8-sig')
                if '\0' in txt or '<!DOCTYPE' in txt.upper() or '<!ENTITY' in txt.upper():raise ValueError('Office XML declarations held')
        kind,_=office.extract(raw) # exact previous bounded archive and external relationship validation
        def xml(name):return ET.fromstring(z.read(name))
        if kind=='docx':
            body=xml('word/document.xml').find(W+'body')
            if body is None:raise ValueError('missing Word document body')
            out=[]
            def para(p,path):
                # Preserve explicit tabs and breaks; only ordinary literal text.
                chunks=[]
                for e in p.iter():
                    if e.tag==W+'t':chunks.append(e.text or '')
                    elif e.tag in (W+'tab',W+'br',W+'cr'):chunks.append(' ')
                ws=plain_words(''.join(chunks))
                if ws:out.append(region('embedded',path,ws,'paragraph' if '/cell/' not in path else 'table_cell_paragraph'))
            for index,e in enumerate(body,1):
                if e.tag==W+'p':para(e,f'body/{index}/paragraph')
                elif e.tag==W+'tbl':
                    for r,row in enumerate(e.findall(W+'tr'),1):
                        for c,cell in enumerate(row.findall(W+'tc'),1):
                            for j,p in enumerate(cell.findall(W+'p'),1):para(p,f'body/{index}/table/row/{r}/cell/{c}/paragraph/{j}')
            return kind,[{'section':1,'label':'Word logical document','unit':'logical-document','regions':out}]
        presentation=xml('ppt/presentation.xml')
        sz=presentation.find(P+'sldSz');width,height=int(sz.attrib['cx']),int(sz.attrib['cy'])
        rels={e.attrib['Id']:e.attrib['Target'] for e in xml('ppt/_rels/presentation.xml.rels')}
        out=[]
        for i,s in enumerate(presentation.findall('.//'+P+'sldId'),1):
            path=posixpath.normpath(posixpath.join('ppt',rels[s.attrib[R+'id']]))
            tree=xml(path);regions=[]
            for k,shape in enumerate(tree.findall('.//'+P+'sp'),1):
                xf=shape.find('./'+P+'spPr/'+A+'xfrm');bounds=None
                if xf is not None and not xf.attrib.get('rot') and not xf.attrib.get('flipH') and not xf.attrib.get('flipV') and shape in tree.findall('./'+P+'cSld/'+P+'spTree/'+P+'sp'):
                    loc=xf.find(A+'off');size=xf.find(A+'ext')
                    if loc is not None and size is not None:
                        x,y=int(loc.attrib['x']),int(loc.attrib['y']);w,h=int(size.attrib['cx']),int(size.attrib['cy'])
                        if 0<=x<x+w<=width and 0<=y<y+h<=height:bounds=box([x/width,y/height,(x+w)/width,(y+h)/height])
                for j,p in enumerate(shape.iter(A+'p'),1):
                    chunks=[(e.text or '') if e.tag==A+'t' else ' ' for e in p.iter() if e.tag in (A+'t',A+'br')]
                    ws=plain_words(''.join(chunks),bounds)
                    if ws:regions.append(region('embedded',f'shape/{k}/paragraph/{j}',ws,'shape_paragraph',bounds))
            out.append({'section':i,'label':f'Slide {i}','unit':'slide','regions':regions})
        return kind,out
def tools_for(kind):
    specs={'pdf':[('pdftotext','-v'),('pdftoppm','-v'),('tesseract','--version')],'image':[('tesseract','--version')]}.get(kind,[])
    values={'layout':'PageFolio Layout 0.4.0'}
    for name,arg in specs:
        p=subprocess.run([name,arg],capture_output=True,timeout=5)
        b=p.stdout or p.stderr
        if p.returncode or not b:raise ValueError('native parser version unavailable')
        values[name]=b.decode(errors='replace').splitlines()[0][:200]
    if kind in ('docx','pptx'):values['ooxml']='PageFolio Office v0.3.0 validation + v0.4.0 region extraction'
    return values
def parse(path,pin):
    path=Path(path)
    if path.is_symlink() or not path.is_file():raise ValueError('regular trusted input required')
    with path.open('rb') as f:raw=f.read(MAX+1)
    if not raw or len(raw)>MAX or digest(raw)!=pin:raise ValueError('input size or exact SHA mismatch')
    if raw.startswith(b'%PDF-'):kind,sections=pdf_sections(raw)
    elif raw.startswith(b'PK\x03\x04'):kind,sections=office_sections(raw)
    else:
        with Image.open(io.BytesIO(raw)) as im:
            if im.format not in ('PNG','JPEG') or getattr(im,'n_frames',1)!=1 or max(im.size)>4000:raise ValueError('bounded PNG/JPEG required')
            b=io.BytesIO();im.convert('RGB').save(b,format='PNG')
        kind='image';sections=[{'section':1,'label':'Image 1','unit':'image','regions':ocr_regions(b.getvalue())}]
    if not sections or len(sections)>20:raise ValueError('section bound')
    totalr=sum(len(s['regions']) for s in sections);totalw=sum(len(r['words']) for s in sections for r in s['regions'])
    if not 1<=totalr<=MAX_REGIONS or totalw>MAX_WORDS:raise ValueError('no text or extraction exceeds region/word bounds')
    toolchain=tools_for(kind)
    for s in sections:
        s['toolchain']=toolchain
        for n,r in enumerate(s['regions'],1):
            r['id']=n
            r['sha256']=digest(encoded({'source':pin,'section':s['section'],'region':r}))
        s['sha256']=digest(encoded({'source':pin,'section':s}))
    return kind,len(raw),sections
def connect(path):
    existed=Path(path).exists() and Path(path).stat().st_size>0
    c=sqlite3.connect(path);c.execute('PRAGMA foreign_keys=ON')
    try:
        c.execute('BEGIN IMMEDIATE')
        tables={x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if not tables:
            if existed:raise ValueError('existing database has no inventory schema; create a new database')
            c.execute('CREATE TABLE docs(id TEXT PRIMARY KEY,title TEXT NOT NULL,kind TEXT NOT NULL,bytes INTEGER NOT NULL)')
            c.execute('CREATE TABLE sections(doc TEXT NOT NULL,number INTEGER NOT NULL,data TEXT NOT NULL,PRIMARY KEY(doc,number),FOREIGN KEY(doc) REFERENCES docs(id))')
            c.execute('CREATE TABLE notes(id INTEGER PRIMARY KEY,doc TEXT NOT NULL,section INTEGER NOT NULL,region INTEGER NOT NULL,pin TEXT NOT NULL,start INTEGER NOT NULL,end INTEGER NOT NULL,text TEXT NOT NULL,FOREIGN KEY(doc,section) REFERENCES sections(doc,number))')
            c.execute('CREATE TABLE inventory(id INTEGER PRIMARY KEY CHECK(id=1),data TEXT NOT NULL,pin TEXT NOT NULL)')
            initial=inventory_for({'documents':[],'sections':[],'notes':[]})
            c.execute('INSERT INTO inventory VALUES(1,?,?)',(encoded(initial).decode(),digest(encoded(initial))))
            c.execute('PRAGMA user_version=2')
        elif tables!={'docs','sections','notes','inventory'} or c.execute('PRAGMA user_version').fetchone()[0]!=2:
            raise ValueError('database schema predates complete inventory or is invalid; create a new database and reimport trusted sources')
        c.commit()
        return c
    except BaseException:
        c.close();raise
def verify_section(doc,s):
    if s['sha256']!=digest(encoded({'source':doc,'section':{k:v for k,v in s.items() if k!='sha256'}})):raise ValueError('section digest mismatch')
    if type(s['section']) is not int or s['section']<1 or type(s['regions']) is not list:raise ValueError('invalid section structure')
    for i,r in enumerate(s['regions'],1):
        if type(r['id']) is not int or r['id']!=i:raise ValueError('region sequence mismatch')
        if r['sha256']!=digest(encoded({'source':doc,'section':s['section'],'region':{k:v for k,v in r.items() if k!='sha256'}})):raise ValueError('region digest mismatch')
    return s
def inventory_for(record):
    docs=record['documents'];ss=record['sections'];ns=record['notes']
    if type(docs)is not list or type(ss)is not list or type(ns)is not list or len(docs)>32:raise ValueError('invalid inventory structure')
    known={}
    for d in docs:
        if type(d) is not dict or set(d)!={'doc','title','kind','bytes','sections'} or d['doc'] in known or not isinstance(d['doc'],str) or not re.fullmatch(r'[0-9a-f]{64}',d['doc']) or type(d['sections']) is not int or not 1<=d['sections']<=20 or type(d['bytes']) is not int or not 1<=d['bytes']<=MAX or d['kind'] not in ('pdf','image','docx','pptx') or not isinstance(d['title'],str) or not 1<=len(d['title'].strip())<=120:raise ValueError('invalid document inventory')
        known[d['doc']]=d
    seen={};by_doc={k:[] for k in known}
    for s in ss:
        doc=s['doc'];n=s['section']
        if doc not in known or (doc,n) in seen or s['title']!=known[doc]['title'] or s['kind']!=known[doc]['kind']:raise ValueError('section document binding')
        verify_section(doc,{k:v for k,v in s.items() if k not in ('doc','title','kind')})
        by_doc[doc].append(s);seen[doc,n]=s
    document_receipts=[]
    for d in docs:
        rows=by_doc[d['doc']]
        if [s['section'] for s in rows]!=list(range(1,d['sections']+1)):raise ValueError('document section count or sequence mismatch')
        document_receipts.append({'document':d,'sections':[{'section':s['section'],'sha256':s['sha256'],'region_count':len(s['regions']),'region_sha256':[r['sha256'] for r in s['regions']]} for s in rows]})
    note_receipts=[]
    for i,n in enumerate(ns,1):
        if type(n['id']) is not int or n['id']!=i or (n['doc'],n['section']) not in seen:raise ValueError('note sequence or orphan mismatch')
        s=seen[n['doc'],n['section']];rr=[r for r in s['regions'] if r['id']==n['region'] and r['sha256']==n['region_sha256']]
        if len(rr)!=1 or type(n['start']) is not int or type(n['end']) is not int or not 0<=n['start']<n['end']<=len(rr[0]['words']) or rr[0]['words'][n['start']:n['end']]!=n['words'] or n['path']!=rr[0]['path'] or n['channel']!=rr[0]['channel'] or n['title']!=s['title'] or not isinstance(n['text'],str) or not 1<=len(n['text'].strip())<=2000:raise ValueError('note citation mismatch')
        note_receipts.append({'id':i,'sha256':digest(encoded(n))})
    return {'schema':'pagefolio.inventory.v1','documents':document_receipts,'note_count':len(ns),'notes':note_receipts}
def database_record(c):
    if c.execute('PRAGMA foreign_key_check').fetchone():raise ValueError('orphan database record')
    docs=[dict(zip(('doc','title','kind','bytes','sections'),x)) for x in c.execute('SELECT d.id,d.title,d.kind,d.bytes,count(s.number) FROM docs d LEFT JOIN sections s ON s.doc=d.id GROUP BY d.id ORDER BY d.title,d.id')]
    out=[]
    for d,t,k,n,raw in c.execute('SELECT d.id,d.title,d.kind,s.number,s.data FROM docs d JOIN sections s ON s.doc=d.id ORDER BY d.title,d.id,s.number'):
        record=verify_section(d,json.loads(raw))
        if n!=record['section']:raise ValueError('section number mismatch')
        out.append({'doc':d,'title':t,'kind':k,**record})
    found={(s['doc'],s['section']):s for s in out};ns=[]
    for nid,d,s,r,p,i,j,t in c.execute('SELECT id,doc,section,region,pin,start,end,text FROM notes ORDER BY id'):
        ss=found.get((d,s))
        if ss is None:raise ValueError('orphan note section')
        rr=[x for x in ss['regions'] if x['id']==r and x['sha256']==p]
        if len(rr)!=1 or not 0<=i<j<=len(rr[0]['words']):raise ValueError('stored note range or pin invalid')
        ns.append({'id':nid,'doc':d,'title':ss['title'],'section':s,'region':r,'region_sha256':p,'channel':rr[0]['channel'],'path':rr[0]['path'],'start':i,'end':j,'text':t,'words':rr[0]['words'][i:j]})
    return {'schema':SCHEMA,'documents':docs,'sections':out,'notes':ns}
def validate_db(c):
    rows=c.execute('SELECT id,data,pin FROM inventory').fetchall()
    if len(rows)!=1 or rows[0][0]!=1:raise ValueError('missing inventory record')
    _,raw,pin=rows[0];old=json.loads(raw)
    if digest(encoded(old))!=pin or raw!=encoded(old).decode():raise ValueError('inventory digest mismatch')
    record=database_record(c);actual=inventory_for(record)
    if actual!=old:raise ValueError('stored inventory does not match complete documents, sections or notes')
    return dict(record,inventory=old,inventory_sha256=pin)
def reseal(c):
    new=inventory_for(database_record(c));c.execute('UPDATE inventory SET data=?,pin=? WHERE id=1',(encoded(new).decode(),digest(encoded(new))))
def read_record(db):
    with closing(connect(db)) as c,c:
        c.execute('BEGIN')
        return validate_db(c)
def ingest(db,path,pin,title):
    if not isinstance(title,str) or not 1<=len(title.strip())<=120:raise ValueError('invalid title')
    kind,size,ss=parse(path,pin)
    with closing(connect(db)) as c,c:
        c.execute('BEGIN IMMEDIATE');validate_db(c)
        if c.execute('SELECT count(*) FROM docs').fetchone()[0]>=32:raise ValueError('library document limit')
        c.execute('INSERT INTO docs VALUES(?,?,?,?)',(pin,title,kind,size))
        c.executemany('INSERT INTO sections VALUES(?,?,?)',[(pin,s['section'],encoded(s).decode()) for s in ss])
        reseal(c)
    return {'doc':pin,'title':title,'kind':kind,'bytes':size,'sections':len(ss),'regions':sum(len(s['regions']) for s in ss)}
def library(db):return read_record(db)['documents']
def sections(db,doc=None,number=None):
    return [s for s in read_record(db)['sections'] if (doc is None or s['doc']==doc) and (number is None or s['section']==number)]
def matches(words,query):
    keys=[w['text'].casefold() for w in words]; q=query.casefold().split()
    return [(i,i+len(q)) for i in range(len(keys)-len(q)+1) if keys[i:i+len(q)]==q]
def search(db,query,channel=None):
    if not query.strip() or len(query)>160:raise ValueError('short exact phrase required')
    out=[]
    for s in sections(db):
        for r in s['regions']:
            if channel and r['channel']!=channel:continue
            for i,j in matches(r['words'],query):
                out.append({'doc':s['doc'],'title':s['title'],'section':s['section'],'label':s['label'],'section_sha256':s['sha256'],'region':r['id'],'region_sha256':r['sha256'],'channel':r['channel'],'path':r['path'],'start':i,'end':j,'words':r['words'][i:j]})
    return out
def getregion(db,doc,section,region_id,pin):
    ss=sections(db,doc,section)
    if len(ss)!=1:raise ValueError('section unavailable')
    found=[r for r in ss[0]['regions'] if r['id']==region_id and r['sha256']==pin]
    if len(found)!=1:raise ValueError('region pin mismatch')
    return ss[0],found[0]
def note(db,doc,section,region_id,pin,start,end,text):
    with closing(connect(db)) as c,c:
        c.execute('BEGIN IMMEDIATE');record=validate_db(c)
        ss=[s for s in record['sections'] if s['doc']==doc and s['section']==section]
        if len(ss)!=1:raise ValueError('section unavailable')
        rr=[r for r in ss[0]['regions'] if r['id']==region_id and r['sha256']==pin]
        if len(rr)!=1 or not 0<=start<end<=len(rr[0]['words']) or not 1<=len(text.strip())<=2000:raise ValueError('invalid note range, region pin or text')
        n=c.execute('INSERT INTO notes(doc,section,region,pin,start,end,text) VALUES(?,?,?,?,?,?,?)',(doc,section,region_id,pin,start,end,text)).lastrowid
        reseal(c)
    return {'note':n,'region_sha256':pin}
def notes(db):return read_record(db)['notes']
def export(db,dest):
    with TemporaryDirectory() as td:
        snapshot=Path(td)/'capture.sqlite'
        with closing(connect(db)) as orig,closing(sqlite3.connect(snapshot)) as copy:orig.backup(copy)
        record=read_record(snapshot)
    esc=lambda x:html.escape(str(x),quote=True)
    h=['<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><title>PageFolio layout evidence</title><style>body{font:16px system-ui;max-width:900px;margin:2rem auto;padding:1rem}article{border:1px solid #aaa;padding:1rem}code{overflow-wrap:anywhere}small{color:#555}</style><h1>PageFolio layout evidence</h1><p>'+esc(CREDIT)+'</p>']
    for s in record['sections']:
        h.append(f'<h2>{esc(s["title"])} — {esc(s["label"])}</h2><small>Source SHA-256: <code>{esc(s["doc"])}</code><br>Section SHA-256: <code>{esc(s["sha256"])}</code></small>')
        for r in s['regions']:
            h.append(f'<article><b>{esc(r["channel"])} · {esc(r["path"])}</b><p>{esc(" ".join(w["text"] for w in r["words"]))}</p><small>Region SHA-256: <code>{esc(r["sha256"])}</code><br>Bounds: {esc(r["box"])}</small></article>')
    h.append('<h2>Review notes</h2>')
    for n in record['notes']:h.append(f'<p>{esc(n["title"])} · section {n["section"]} · region {n["region"]} · {esc(n["text"])}</p>')
    out=io.BytesIO();payload={'evidence.json':encoded(record)+b'\n','review.html':''.join(h).encode()}
    payload['SHA256SUMS']=''.join(f'{digest(v)}  {k}\n' for k,v in sorted(payload.items())).encode()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for k,v in sorted(payload.items()):
            info=zipfile.ZipInfo(k,(2026,12,24,0,0,0));info.external_attr=0o100644<<16;z.writestr(info,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    b=out.getvalue()
    if len(b)>64*1024*1024 or sum(len(x) for x in payload.values())>128*1024*1024:raise ValueError('export size limit')
    with Path(dest).open('xb') as f:f.write(b)
    return {'bytes':len(b),'sha256':digest(b),'documents':len(record['documents']),'sections':len(record['sections']),'notes':len(record['notes'])}
def verify_export(path,expected):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError('regular export required')
    with p.open('rb') as f:raw=f.read(64*1024*1024+1)
    if len(raw)>64*1024*1024 or digest(raw)!=expected:raise ValueError('export exact SHA mismatch or size')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if sorted(x.filename for x in infos)!=['SHA256SUMS','evidence.json','review.html'] or sum(x.file_size for x in infos)>128*1024*1024:raise ValueError('export member mismatch')
        b={k:z.read(k) for k in ('evidence.json','review.html')}
        check=''.join(f'{digest(v)}  {k}\n' for k,v in sorted(b.items())).encode()
        if z.read('SHA256SUMS')!=check:raise ValueError('export member digest mismatch')
        r=json.loads(b['evidence.json'])
        if r['schema']!=SCHEMA:raise ValueError('export schema mismatch')
        calculated=inventory_for(r)
        if r['inventory']!=calculated or r['inventory_sha256']!=digest(encoded(calculated)):raise ValueError('export inventory mismatch')
    return {'status':'verified','sha256':expected,'sections':len(r['sections']),'notes':len(r['notes'])}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',required=True);q=p.add_subparsers(dest='cmd',required=True)
    x=q.add_parser('add');x.add_argument('path');x.add_argument('pin');x.add_argument('title')
    q.add_parser('list')
    x=q.add_parser('page');x.add_argument('doc');x.add_argument('section',type=int)
    x=q.add_parser('search');x.add_argument('phrase');x.add_argument('--channel',choices=['embedded','ocr'])
    x=q.add_parser('note');x.add_argument('doc');x.add_argument('section',type=int);x.add_argument('region',type=int);x.add_argument('pin');x.add_argument('start',type=int);x.add_argument('end',type=int);x.add_argument('text')
    q.add_parser('notes')
    x=q.add_parser('export');x.add_argument('output')
    q.add_parser('verify')
    x=q.add_parser('verify-export');x.add_argument('path');x.add_argument('pin')
    a=p.parse_args();print(CREDIT,file=sys.stderr)
    try:
        if a.cmd=='add':r=ingest(a.db,a.path,a.pin,a.title)
        elif a.cmd=='list':r=library(a.db)
        elif a.cmd=='page':
            ss=sections(a.db,a.doc,a.section)
            if len(ss)!=1:raise ValueError('section unavailable')
            r=ss[0]
        elif a.cmd=='search':r=search(a.db,a.phrase,a.channel)
        elif a.cmd=='note':r=note(a.db,a.doc,a.section,a.region,a.pin,a.start,a.end,a.text)
        elif a.cmd=='notes':r=notes(a.db)
        elif a.cmd=='export':r=export(a.db,a.output)
        elif a.cmd=='verify-export':r=verify_export(a.path,a.pin)
        else:
            record=read_record(a.db);r={'documents':len(record['documents']),'sections':len(record['sections']),'notes':len(record['notes']),'status':'verified','inventory_sha256':record['inventory_sha256']}
        print(json.dumps(r,ensure_ascii=True,indent=2,allow_nan=False))
    except Exception as e:p.exit(2,ascii(str(e))+'\n')
if __name__=='__main__':main()
