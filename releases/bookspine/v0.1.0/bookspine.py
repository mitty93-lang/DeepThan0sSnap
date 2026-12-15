"""Read the linear XHTML spine of a local EPUB as plain UTF-8 text."""
import argparse
from pathlib import Path
import posixpath
import re
import sys
from urllib.parse import unquote,urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile,BadZipFile

C='urn:oasis:names:tc:opendocument:xmlns:container'
O='http://www.idpf.org/2007/opf'
X='http://www.w3.org/1999/xhtml'
BLOCK={'p','h1','h2','h3','h4','li','section','article','blockquote','div','br','pre','tr','td'}
OMIT={'script','style','template','svg','math','audio','video','iframe','nav','aside'}
def read(z,path):
    info=z.getinfo(path)
    if info.file_size>4<<20:raise ValueError('XML part too large')
    text=z.read(info).decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)\b',text,re.I):raise ValueError('DTD or entity declaration refused')
    return ET.fromstring(text)
def safe(base,url):
    u=urlsplit(url)
    if u.scheme or u.netloc or u.query or u.fragment:raise ValueError('nonlocal or fragment URL refused')
    s=unquote(u.path,errors='strict')
    if not s or s.startswith('/') or '\\' in s or any(ord(c)<32 or c==127 for c in s):raise ValueError('invalid archive link')
    p=posixpath.normpath(posixpath.join(base,s))
    if p in ('.','..') or p.startswith('../'):raise ValueError('archive path escapes root')
    return p
def body_text(root):
    body=root.find(f'{{{X}}}body')
    if root.tag!=f'{{{X}}}html' or body is None:raise ValueError('not XHTML with body')
    title=root.find(f'{{{X}}}head/{{{X}}}title')
    parts=[]
    def walk(node):
        tag=node.tag.rsplit('}',1)[-1]
        if tag in OMIT or 'hidden' in node.attrib or node.attrib.get('aria-hidden')=='true':return
        if tag in BLOCK:parts.append('\n')
        if node.text:parts.append(node.text.replace('\n',' '))
        for child in node:
            walk(child)
            if child.tail:parts.append(child.tail.replace('\n',' '))
        if tag in BLOCK:parts.append('\n')
    walk(body)
    rows=[' '.join(s.split()) for s in ''.join(parts).splitlines()]
    return (' '.join(''.join(title.itertext()).split()) if title is not None else ''),'\n'.join(s for s in rows if s)
def collect(path,skip_missing):
    with ZipFile(path) as z:
        members=z.infolist()
        if len(members)>5000 or sum(i.file_size for i in members)>128<<20 or len({i.filename for i in members})!=len(members):
            raise ValueError('archive bounds or duplicate ZIP names')
        if z.getinfo('mimetype').file_size!=20 or z.read('mimetype')!=b'application/epub+zip':
            raise ValueError('incorrect EPUB mimetype')
        container=read(z,'META-INF/container.xml')
        candidates=[e for e in container.findall(f'./{{{C}}}rootfiles/{{{C}}}rootfile') if e.attrib.get('media-type')=='application/oebps-package+xml']
        if len(candidates)!=1:raise ValueError('exactly one package document required')
        opf=safe('',candidates[0].attrib['full-path'])
        pkg=read(z,opf)
        manifests={}
        for e in pkg.findall(f'./{{{O}}}manifest/{{{O}}}item'):
            key=e.attrib['id']
            if key in manifests:raise ValueError('duplicate item ID')
            manifests[key]=e.attrib
        refs=pkg.findall(f'./{{{O}}}spine/{{{O}}}itemref')
        if not 1<=len(refs)<=500:raise ValueError('spine length outside bounds')
        chapters=[]
        for e in refs:
            if e.attrib.get('linear')=='no':continue
            item=manifests[e.attrib['idref']]
            if item.get('media-type')!='application/xhtml+xml':
                if skip_missing:continue
                raise ValueError('non-XHTML linear spine item')
            target=safe(posixpath.dirname(opf),item['href'])
            chapters.append(body_text(read(z,target)))
        if not chapters:raise ValueError('no eligible linear chapters')
        return chapters
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('epub',type=Path);p.add_argument('--skip-non-xhtml',action='store_true')
    a=p.parse_args()
    try:
        text='\n\n'.join(f'Chapter {i}: {title}'+'\n\n'+content if title else f'Chapter {i}\n\n{content}' for i,(title,content) in enumerate(collect(a.epub,a.skip_non_xhtml),1))+'\n'
        sys.stdout.buffer.write(text.encode('utf-8'));return 0
    except (OSError,KeyError,ValueError,RuntimeError,ET.ParseError,BadZipFile,RecursionError) as e:
        print(f'BookSpine: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
