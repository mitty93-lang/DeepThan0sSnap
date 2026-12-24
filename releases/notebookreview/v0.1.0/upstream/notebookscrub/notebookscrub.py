"""Create a review copy of a Jupyter notebook without executing any code."""
import argparse,hashlib,json,os,re,sys,tempfile
from pathlib import Path

LIMIT=16<<20
ID=re.compile(r'[A-Za-z0-9_-]{1,64}\Z')
ATTACH=re.compile(r'attachment\s*:',re.I)
def unique(items):
    obj={}
    for k,v in items:
        if k in obj:raise ValueError('duplicate JSON key')
        obj[k]=v
    return obj
def invalid_number(s):raise ValueError('nonfinite JSON token')
def read(p):
    with p.open('rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('notebook exceeds 16 MiB')
    return b
def scrub(raw):
    x=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_number)
    if not isinstance(x,dict) or set(x)!={'nbformat','nbformat_minor','metadata','cells'} or x['nbformat']!=4 or type(x['nbformat_minor']) is not int or not 0<=x['nbformat_minor']<=5:
        raise ValueError('expected notebook format 4.0–4.5 with standard top-level fields')
    if not isinstance(x['cells'],list) or len(x['cells'])>10000 or not isinstance(x['metadata'],dict):
        raise ValueError('invalid notebook cells or metadata')
    ids=set(); result=[]; attachments=output=metadata=cleared_execution=0
    for c in x['cells']:
        if not isinstance(c,dict) or c.get('cell_type') not in ('code','markdown','raw') or not isinstance(c.get('metadata'),dict):
            raise ValueError('invalid cell')
        kind=c['cell_type']
        allowed={'cell_type','metadata','source','id'}|({'outputs','execution_count'} if kind=='code' else {'attachments'})
        if set(c)-allowed:raise ValueError('unknown cell fields')
        source=c.get('source')
        if not (isinstance(source,str) or isinstance(source,list) and all(isinstance(p,str) for p in source)):
            raise ValueError('invalid cell source')
        merged=''.join(source) if isinstance(source,list) else source
        merged.encode('utf-8')
        if kind=='markdown' and ATTACH.search(merged):
            raise ValueError('refusing to leave unresolved attachment references; edit source independently')
        clean=dict(cell_type=kind,metadata={},source=source)
        ident=c.get('id')
        if 'id' in c:
            if not isinstance(ident,str) or not ID.fullmatch(ident) or ident in ids:
                raise ValueError('invalid or repeated cell ID')
            ids.add(ident);clean['id']=ident
        elif x['nbformat_minor']>=5:
            raise ValueError('notebook v4.5 requires cell IDs')
        if kind=='code':
            if not isinstance(c.get('outputs'),list) or 'execution_count' not in c or (c['execution_count'] is not None and (type(c['execution_count']) is not int or c['execution_count']<0)):
                raise ValueError('invalid code output or execution counter')
            output+=len(c['outputs']);cleared_execution+=c['execution_count'] is not None
            clean.update(outputs=[],execution_count=None)
        if 'attachments' in c:
            if not isinstance(c['attachments'],dict):raise ValueError('invalid attachments')
            attachments+=len(c['attachments'])
        metadata+=len(c['metadata'])
        result.append(clean)
    value=dict(nbformat=4,nbformat_minor=x['nbformat_minor'],metadata={},cells=result)
    payload=(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode('utf-8')
    return payload,dict(input_sha256=hashlib.sha256(raw).hexdigest(),output_sha256=hashlib.sha256(payload).hexdigest(),
        cells_retained=len(result),output_records_removed=output,attachments_removed=attachments,
        execution_counts_cleared=cleared_execution,top_metadata_fields_removed=len(x['metadata']),cell_metadata_fields_removed=metadata)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args()
    try:
        payload,receipt=scrub(read(a.source))
        with tempfile.TemporaryDirectory(prefix='notebookscrub-',dir=a.output.parent) as t:
            stage=Path(t)/'copy';stage.write_bytes(payload)
            os.link(stage,a.output)
        print(json.dumps(receipt,indent=2));return 0
    except (OSError,ValueError,RecursionError) as e:
        print(f'NotebookScrub: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
