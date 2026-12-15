"""Join explicitly ordered local CSV pages with exact row provenance."""
import argparse,csv,hashlib,io,json,re,sys
from pathlib import Path
MAX=12<<20
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,100}\.csv\Z',re.I)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
def load(p,cap):
    with p.open('rb') as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError('input exceeds bound')
    return b
def run(root,spec):
    root=root.resolve(strict=True)
    obj=json.loads(load(spec,1<<20),object_pairs_hook=unique)
    if not isinstance(obj,dict) or set(obj)!={'header','key','pages'}:raise ValueError('invalid manifest schema')
    hdr,key,pages=(obj[k] for k in ('header','key','pages'))
    if not isinstance(hdr,list) or not 1<=len(hdr)<=80 or any(not isinstance(s,str) or not s.strip() or len(s)>200 for s in hdr) or len(set(hdr))!=len(hdr) or key not in hdr:
        raise ValueError('invalid header or key column')
    if not root.is_dir() or not isinstance(pages,list) or not 1<=len(pages)<=100:raise ValueError('invalid page roster or root')
    keycol=hdr.index(key);used=0;seen_pages=set();seen_keys=set()
    data=[]; provenance=[]; page_receipts=[]
    for pg in pages:
        if not isinstance(pg,dict) or set(pg)!={'file','sha256'}:raise ValueError('invalid page declaration')
        name,digest=pg['file'],pg['sha256']
        if not isinstance(name,str) or not NAME.fullmatch(name) or name.casefold() in seen_pages:
            raise ValueError('invalid or duplicate page filename')
        seen_pages.add(name.casefold())
        p=root/name
        if p.resolve(strict=True)!=p or not p.is_file():raise ValueError('page alias or nonfile refused')
        raw=load(p,MAX-used);used+=len(raw)
        if sha(raw)!=digest:raise ValueError(f'page digest mismatch: {name}')
        it=csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True)
        if next(it,None)!=hdr:raise ValueError(f'changed or absent header: {name}')
        n=0
        while True:
            start=it.line_num+1
            row=next(it,None)
            if row is None:break
            if len(row)!=len(hdr) or row==hdr or not row[keycol].strip():raise ValueError(f'invalid data record: {name}:{start}')
            label=row[keycol]
            if label in seen_keys:raise ValueError(f'duplicate row key at {name}:{start}')
            if len(data)>=100000:raise ValueError('row count exceeds limit')
            seen_keys.add(label);data.append(row);n+=1
            provenance.append(dict(output_record=len(data),page=name,source_lines=[start,it.line_num]))
        page_receipts.append(dict(file=name,sha256=digest,records=n))
    if not data:raise ValueError('no records in the supplied pages')
    return hdr,data,dict(key_column=key,records=len(data),pages=page_receipts,provenance=provenance)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('manifest',type=Path);p.add_argument('--receipt',action='store_true')
    a=p.parse_args()
    try:
        header,rows,receipt=run(a.root,a.manifest)
        if a.receipt:sys.stdout.buffer.write((json.dumps(receipt,indent=2)+'\n').encode())
        else:
            s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\r\n')
            w.writerow(header); w.writerows(rows);sys.stdout.buffer.write(s.getvalue().encode('utf-8'))
        return 0
    except (OSError,ValueError,TypeError,csv.Error,RecursionError) as e:
        print(f'TableJoin: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
