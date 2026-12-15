"""Export simple DOCX narrative and its linked footnotes to inert local HTML."""
import argparse,html,re,sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile,BadZipFile
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/package/2006/relationships'
def q(k):return '{'+W+'}'+k
def read(z,p):
    i=z.getinfo(p)
    if i.file_size>6<<20:raise ValueError('XML part too large')
    t=z.read(i).decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)\b',t,re.I):raise ValueError('DTD or entity declaration refused')
    return ET.fromstring(t)
def paragraph(p,ref=None):
    parts=[]
    for r in p.findall('.//'+q('r')):
        for node in r:
            if node.tag==q('t'):parts.append(html.escape(node.text or ''))
            elif node.tag==q('tab'):parts.append('&#9;')
            elif node.tag in (q('br'),q('cr')):parts.append('<br>')
            elif node.tag==q('footnoteReference'):
                if ref is None:raise ValueError('nested footnote reference')
                parts.append(ref(node.get(q('id'))))
    return '<p>'+''.join(parts)+'</p>'
def notes_part(z):
    rels=read(z,'word/_rels/document.xml.rels')
    if rels.tag!='{'+P+'}Relationships':raise ValueError('invalid relationships root')
    rel=[r for r in rels if r.tag=='{'+P+'}Relationship' and r.get('Type')==R+'/footnotes']
    if len(rel)!=1 or rel[0].get('TargetMode','Internal')!='Internal':
        raise ValueError('expected exactly one local notes relationship')
    if rel[0].get('Target') not in ('footnotes.xml','/word/footnotes.xml'):
        raise ValueError('unsupported notes part location')
    return read(z,'word/footnotes.xml')
def export(path):
    if path.stat().st_size>64<<20:raise ValueError('archive exceeds 64 MiB')
    with ZipFile(path) as z:
        ls=z.infolist()
        if len(ls)>5000 or sum(i.file_size for i in ls)>128<<20 or len({i.filename for i in ls})!=len(ls):
            raise ValueError('archive bounds or duplicate names')
        doc=read(z,'word/document.xml')
        body=doc.find(q('body'))
        if doc.tag!=q('document') or body is None:raise ValueError('invalid DOCX document')
        visited=[];back={}
        def ref(raw):
            if raw is None or not re.fullmatch('[0-9]{1,8}',raw):raise ValueError('invalid footnote reference')
            ident=int(raw)
            if ident not in back:
                if len(back)>=2500:raise ValueError('too many footnotes')
                back[ident]=[];visited.append(ident)
            anchor=f'cite-{ident}-{len(back[ident])+1}'
            back[ident].append(anchor)
            ordinal=visited.index(ident)+1
            return f'<sup><a id="{anchor}" href="#note-{ident}">{ordinal}</a></sup>'
        body_html=[]
        for p in body.findall(q('p')):body_html.append(paragraph(p,ref))
        definition={}
        if visited:
            f=notes_part(z)
            if f.tag!=q('footnotes'):raise ValueError('invalid notes part')
            for note in f.findall(q('footnote')):
                if note.get(q('type'),'normal')!='normal':continue
                raw=note.get(q('id'))
                if raw is None or not re.fullmatch('[0-9]{1,8}',raw):raise ValueError('invalid footnote ID')
                ident=int(raw)
                if ident in definition:raise ValueError('duplicate footnote ID')
                definition[ident]=note
        if not set(back)<=definition.keys():raise ValueError('unresolved footnote ID')
        out=['<!doctype html><html lang="en"><meta charset="utf-8"><title>Document reading copy</title><main><h1>Document reading copy</h1>',*body_html]
        if visited:
            out.append('<section aria-label="Footnotes"><h2>Footnotes</h2><ol>')
            for ident in visited:
                out.append(f'<li id="note-{ident}">')
                out.extend(paragraph(p) for p in definition[ident].findall(q('p')))
                for i,anchor in enumerate(back[ident],1):out.append(f'<a href="#{anchor}">Return to reference {i}</a> ')
                out.append('</li>')
            out.append('</ol></section>')
        out.append('</main></html>')
    return '\n'.join(out)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);a=p.parse_args()
    try:
        sys.stdout.buffer.write(export(a.source).encode('utf-8'));return 0
    except (ValueError,OSError,KeyError,RuntimeError,ET.ParseError,BadZipFile) as e:
        print(f'NoteAnchor: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
