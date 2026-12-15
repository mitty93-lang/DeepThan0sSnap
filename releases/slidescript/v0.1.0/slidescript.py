"""Export a local PPTX as a standalone text rehearsal guide."""
import argparse
from html import escape
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

P='http://schemas.openxmlformats.org/presentationml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
NS={'p':P,'a':A,'r':R,'pkg':PKG}

def xml(z,path):
    i=z.getinfo(path)
    if i.file_size>4<<20:
        raise ValueError('XML part exceeds 4 MiB')
    b=z.read(i)
    s=b.decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)\b',s,re.I):
        raise ValueError('DTD and entity declarations are unsupported')
    return ET.fromstring(s)

def relpath(part):
    p=PurePosixPath(part)
    return str(p.parent/'_rels'/(p.name+'.rels'))

def relationships(z,part,required=True):
    try:
        doc=xml(z,relpath(part))
    except KeyError:
        if required:
            raise
        return {}
    if doc.tag!='{'+PKG+'}Relationships':
        raise ValueError('unexpected relationship XML root')
    out={}
    for el in doc:
        if el.tag!='{'+PKG+'}Relationship':
            continue
        rid=el.attrib.get('Id')
        if not rid or rid in out:
            raise ValueError('missing or duplicate relationship ID')
        out[rid]=el.attrib
    return out

def local(part,rel,kind,folder):
    if rel.get('Type')!=R+'/'+kind or rel.get('TargetMode','Internal')!='Internal':
        raise ValueError(f'refused nonlocal or invalid {kind}')
    t=rel.get('Target','')
    if not re.fullmatch(r'[A-Za-z0-9_.\-/]+',t):
        raise ValueError('invalid relationship path')
    p=posixpath.normpath(t.lstrip('/') if t.startswith('/') else posixpath.join(posixpath.dirname(part),t))
    if not p.startswith(folder+'/') or not p.endswith('.xml'):
        raise ValueError(f'{kind} points outside allowed parts')
    return p

def paragraphs(part):
    lines=[]
    for node in part.findall('.//a:p',NS):
        pieces=[]
        for run in node:
            if run.tag=='{'+A+'}br':
                pieces.append('\n')
            elif run.tag in ('{'+A+'}r','{'+A+'}fld'):
                t=run.find('a:t',NS)
                if t is not None:
                    pieces.append(t.text or '')
        value=''.join(pieces).strip()
        if value:
            lines.append(value)
    return lines

def slide_text(slide):
    tree=slide.find('./p:cSld/p:spTree',NS)
    if tree is None:
        raise ValueError('slide is missing its shape tree')
    title=[]
    body=[]
    cells=[]
    for shape in tree.findall('.//p:sp',NS):
        ph=shape.find('./p:nvSpPr/p:nvPr/p:ph',NS)
        if ph is not None and ph.attrib.get('type') in ('title','ctrTitle'):
            title+=paragraphs(shape)
        else:
            body+=paragraphs(shape)
    for table in tree.findall('.//a:tbl',NS):
        for row in table.findall('a:tr',NS):
            cells.append([' / '.join(paragraphs(c)) for c in row.findall('a:tc',NS)])
    return title,body,cells

def export(path,include):
    with ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>4000 or sum(i.file_size for i in infos)>128<<20 or len({i.filename for i in infos})!=len(infos):
            raise ValueError('archive exceeds safety bounds or has duplicate entries')
        part='ppt/presentation.xml'
        doc=xml(z,part)
        rels=relationships(z,part)
        ids=doc.findall('./p:sldIdLst/p:sldId',NS)
        if not 1<=len(ids)<=500:
            raise ValueError('expected 1 to 500 listed slides')
        sections=[]
        visited=set()
        for n,node in enumerate(ids,1):
            sp=local(part,rels[node.attrib['{'+R+'}id']],'slide','ppt/slides')
            if sp in visited:
                raise ValueError('duplicate listed slide')
            visited.add(sp)
            slide=xml(z,sp)
            if slide.tag!='{'+P+'}sld':
                raise ValueError('slide part has wrong root')
            title,body,cells=slide_text(slide)
            notes=[]
            if include:
                rel=[v for v in relationships(z,sp,False).values() if v.get('Type')==R+'/notesSlide']
                if len(rel)>1:
                    raise ValueError('duplicate notes part')
                if rel:
                    np=xml(z,local(sp,rel[0],'notesSlide','ppt/notesSlides'))
                    if np.tag!='{'+P+'}notes':
                        raise ValueError('notes part has wrong root')
                    for shape in np.findall('.//p:sp',NS):
                        ph=shape.find('./p:nvSpPr/p:nvPr/p:ph',NS)
                        if ph is not None and ph.attrib.get('type')=='body':
                            notes+=paragraphs(shape)
            sections.append((n,' / '.join(title),body,cells,notes,slide.attrib.get('show')=='0'))
    return sections

def render(slides):
    o=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Slide rehearsal transcript</title><main><h1>Slide rehearsal transcript</h1>','<nav aria-label="Slides"><ol>']
    for n,t,_,_,_,hidden in slides:
        o.append(f'<li><a href="#slide-{n}">{escape(t or f"Slide {n}")}{" (hidden)" if hidden else ""}</a></li>')
    o.append('</ol></nav>')
    for n,t,body,table,notes,hidden in slides:
        heading=f'Slide {n}'+(f': {t}' if t else '')+(' (hidden)' if hidden else '')
        o.append(f'<section id="slide-{n}"><h2>{escape(heading)}</h2>')
        for x in body:
            o.append(f'<p>{escape(x)}</p>')
        if table:
            o.append('<h3>Table rows</h3><ul>')
            o.extend(f'<li>{escape(" | ".join(row))}</li>' for row in table)
            o.append('</ul>')
        if notes:
            o.append('<h3>Speaker notes</h3>')
            o.extend(f'<p>{escape(v)}</p>' for v in notes)
        o.append('</section>')
    o.append('</main></html>')
    return '\n'.join(o)+'\n'

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pptx',type=Path)
    cli.add_argument('--notes',action='store_true',help='include private speaker notes explicitly')
    a=cli.parse_args()
    try:
        data=render(export(a.pptx,a.notes)).encode('utf-8')
        sys.stdout.buffer.write(data)
        return 0
    except (OSError,ValueError,KeyError,RuntimeError,ET.ParseError,BadZipFile) as e:
        print(f'SlideScript: {e}',file=sys.stderr)
        return 2
if __name__=='__main__':
    raise SystemExit(main())
