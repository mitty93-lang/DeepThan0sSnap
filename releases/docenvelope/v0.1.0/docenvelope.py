"""Create or verify an offline ZIP handoff from explicitly listed local documents."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

MAX_COUNT=200
MAX_FILE=4<<20
MAX_TOTAL=24<<20
CATALOG='ENVELOPE.json'
SUFFIXES={'.txt','.md','.csv','.json','.pdf','.docx','.pptx','.xlsx','.html','.png','.jpg','.jpeg'}
PATH_RE=re.compile(r'[A-Za-z0-9_][A-Za-z0-9_. -]*(?:/[A-Za-z0-9_][A-Za-z0-9_. -]*)*\Z')

def sha(data):
    return hashlib.sha256(data).hexdigest()

def no_duplicates(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError('duplicate JSON attribute')
        out[key]=value
    return out

def label(value):
    if not isinstance(value,str) or len(value)>240 or not PATH_RE.fullmatch(value):
        raise ValueError('invalid portable relative path')
    if PurePosixPath(value).suffix.lower() not in SUFFIXES:
        raise ValueError('unsupported document extension')
    for p in PurePosixPath(value).parts:
        stem=p.split('.')[0].upper()
        if p.endswith(('.', ' ')) or stem in {'CON','PRN','AUX','NUL','COM1','COM2','COM3','COM4','COM5','COM6','COM7','COM8','COM9','LPT1','LPT2','LPT3','LPT4','LPT5','LPT6','LPT7','LPT8','LPT9'}:
            raise ValueError('Windows-incompatible path')
    return value

def validate_labels(names):
    if not isinstance(names,list) or not 1<=len(names)<=MAX_COUNT:
        raise ValueError('expected between 1 and 200 documents')
    names=[label(n) for n in names]
    seen={}
    files=set()
    for n in names:
        p=PurePosixPath(n)
        for part in (p,*p.parents):
            if part==PurePosixPath('.'):
                continue
            v=str(part)
            if seen.setdefault(v.casefold(),v)!=v:
                raise ValueError('case-insensitive path conflict')
        if n in files:
            raise ValueError('duplicate document')
        files.add(n)
    if any(str(parent) in files for n in files for parent in PurePosixPath(n).parents):
        raise ValueError('directory and file collision')
    return sorted(names)

def read(path,maximum):
    with path.open('rb') as f:
        data=f.read(maximum+1)
    if len(data)>maximum:
        raise ValueError('size limit exceeded')
    return data

def row(name,data):
    return dict(path=name,bytes=len(data),sha256=sha(data))

def create(root,spec,output):
    names=validate_labels(json.loads(read(spec,65536),object_pairs_hook=no_duplicates))
    base=root.resolve(strict=True)
    if not base.is_dir():
        raise ValueError('document root is not a directory')
    contents={}
    total=0
    for n in names:
        p=base.joinpath(*PurePosixPath(n).parts)
        if not p.resolve(strict=True).is_relative_to(base) or not p.is_file():
            raise ValueError('document escapes root or is not a regular file')
        if p.resolve(strict=True)!=p:
            raise ValueError('symbolic-link aliases are not allowed')
        b=read(p,min(MAX_FILE,MAX_TOTAL-total));total+=len(b)
        contents[n]=b
    receipt=dict(schema='docenvelope.v1',documents=[row(n,contents[n]) for n in names])
    payload=json.dumps(receipt,indent=2).encode('utf-8')+b'\n'
    with tempfile.TemporaryDirectory(prefix='docenvelope-',dir=output.parent) as d:
        stage=Path(d)/'stage.zip'
        with ZipFile(stage,'w') as z:
            for n,b in [(CATALOG,payload),*((f'documents/{k}',contents[k]) for k in names)]:
                info=ZipInfo(n,(1980,1,1,0,0,0))
                info.create_system=3
                info.external_attr=0o100644<<16
                z.writestr(info,b,compress_type=ZIP_DEFLATED,compresslevel=9)
        # Validation precedes a no-overwrite publication within the same filesystem.
        verify(stage)
        os.link(stage,output)
    return receipt

def verify(path):
    with ZipFile(path) as z:
        infos=z.infolist()
        labels=[i.filename for i in infos]
        if not 2<=len(labels)<=MAX_COUNT+1 or len(set(labels))!=len(labels) or CATALOG not in labels:
            raise ValueError('malformed archive members')
        if any(i.is_dir() or i.flag_bits&1 or ((i.external_attr>>16)&0o170000) not in (0,0o100000)
               or i.file_size>(131072 if i.filename==CATALOG else MAX_FILE) for i in infos):
            raise ValueError('unsupported archive member type or size')
        if sum(i.file_size for i in infos if i.filename!=CATALOG)>MAX_TOTAL:
            raise ValueError('total document size exceeded')
        r=json.loads(z.read(CATALOG),object_pairs_hook=no_duplicates)
        if not isinstance(r,dict) or set(r)!={'schema','documents'} or r['schema']!='docenvelope.v1' or not isinstance(r['documents'],list):
            raise ValueError('invalid archive manifest')
        if any(not isinstance(d,dict) or set(d)!={'path','bytes','sha256'} or type(d['bytes']) is not int
                or not 0<=d['bytes']<=MAX_FILE or not isinstance(d['sha256'],str) for d in r['documents']):
            raise ValueError('invalid document record')
        names=validate_labels([d['path'] for d in r['documents']])
        if set(labels)!={CATALOG,*(f'documents/{n}' for n in names)}:
            raise ValueError('archive membership differs from envelope')
        actual=[row(n,z.read(f'documents/{n}')) for n in names]
        if r['documents']!=actual:
            raise ValueError('document bytes differ from envelope')
        return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('create');a.add_argument('root',type=Path);a.add_argument('manifest',type=Path);a.add_argument('output',type=Path)
    a=sub.add_parser('verify');a.add_argument('archive',type=Path)
    a=p.parse_args()
    try:
        result=create(a.root,a.manifest,a.output) if a.cmd=='create' else verify(a.archive)
        print(json.dumps(result,indent=2))
        return 0
    except (ValueError,KeyError,OSError,RuntimeError,BadZipFile,NotImplementedError,RecursionError) as exc:
        print(f'DocEnvelope: {exc}',file=sys.stderr)
        return 2
if __name__=='__main__':
    raise SystemExit(main())
