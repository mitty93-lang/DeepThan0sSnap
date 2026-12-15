"""Map Python definitions and recover exact checked source lines without importing them."""
import argparse,ast,hashlib,io,json,re,sys,tokenize
from pathlib import Path,PurePosixPath

LIMIT=1<<20
def sha(b):return hashlib.sha256(b).hexdigest()
def choose(base,rel):
    if not isinstance(rel,str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*\.py',rel) or any(p in ('.','..') for p in rel.split('/')):
        raise ValueError('expected portable relative .py path')
    f=base.joinpath(*PurePosixPath(rel).parts)
    if f.resolve(strict=True)!=f or not f.is_file():raise ValueError('source alias or nonfile refused')
    return f
def read(f,n=LIMIT):
    with f.open('rb') as h:b=h.read(n+1)
    if len(b)>n:raise ValueError('source or atlas too large')
    return b
def map_file(base,rel):
    raw=read(choose(base,rel))
    encoding=tokenize.detect_encoding(io.BytesIO(raw).readline)[0]
    decoded=raw.decode(encoding)
    tree=ast.parse(decoded,filename=rel)
    symbols=[]
    class Visitor(ast.NodeVisitor):
        path=[]
        def add(self,n,kind):
            name='.'.join(self.path+[n.name])
            start=min([n.lineno]+[v.lineno for v in n.decorator_list])
            ident=f'{rel}:{name}@{start}'
            symbols.append(dict(id=ident,kind=kind,qualified_name=name,start=start,end=n.end_lineno,decorators=len(n.decorator_list)))
            self.path.append(n.name)
            self.generic_visit(n)
            self.path.pop()
        def visit_ClassDef(self,n): self.add(n,'class')
        def visit_FunctionDef(self,n): self.add(n,'function')
        def visit_AsyncFunctionDef(self,n): self.add(n,'async_function')
    Visitor().visit(tree)
    data=raw.splitlines(keepends=True)
    for s in symbols:s['excerpt_sha256']=sha(b''.join(data[s['start']-1:s['end']]))
    return dict(file=rel,sha256=sha(raw),encoding=encoding,symbols=symbols)
def build(base,paths):
    if not 1<=len(paths)<=100 or len(set(p.casefold() for p in paths))!=len(paths):
        raise ValueError('expected 1 to 100 unique .py files')
    return dict(schema='symbolatlas.v1',sources=[map_file(base,p) for p in sorted(paths)])
def excerpt(base,index,ident):
    atlas=json.loads(read(index,16<<20))
    if not isinstance(atlas,dict) or atlas.get('schema')!='symbolatlas.v1' or not isinstance(atlas.get('sources'),list):
        raise ValueError('invalid atlas')
    matches=[]
    for source in atlas['sources']:
        if not isinstance(source,dict) or not isinstance(source.get('symbols'),list):raise ValueError('invalid atlas source')
        for symbol in source['symbols']:
            if not isinstance(symbol,dict):raise ValueError('invalid atlas symbol')
            if symbol.get('id')==ident:matches.append((source,symbol))
    if len(matches)!=1:raise ValueError('symbol ID not found or ambiguous')
    source,s=matches[0]
    generated=map_file(base,source['file'])
    raw=read(choose(base,source['file']))
    if sha(raw)!=source.get('sha256') or sha(raw)!=generated['sha256'] or s not in generated['symbols']:
        raise ValueError('source or symbol record changed')
    output=b''.join(raw.splitlines(keepends=True)[s['start']-1:s['end']])
    if sha(output)!=s['excerpt_sha256']:raise ValueError('excerpt fingerprint mismatch')
    return output
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    a=sub.add_parser('index');a.add_argument('root',type=Path);a.add_argument('files',nargs='+')
    a=sub.add_parser('excerpt');a.add_argument('root',type=Path);a.add_argument('atlas',type=Path);a.add_argument('symbol')
    a=p.parse_args()
    try:
        root=a.root.resolve(strict=True)
        if not root.is_dir():raise ValueError('root must be a directory')
        if a.mode=='index':print(json.dumps(build(root,a.files),indent=2))
        else:sys.stdout.buffer.write(excerpt(root,a.atlas,a.symbol))
        return 0
    except (OSError,ValueError,SyntaxError,LookupError,RecursionError) as e:
        print(f'SymbolAtlas: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
