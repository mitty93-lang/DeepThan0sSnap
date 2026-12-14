"""Export a named range and its header relationships to standalone HTML."""
import argparse
import hashlib
import html
import io
import posixpath
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

MAIN = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
DOC = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
REL = '{http://schemas.openxmlformats.org/package/2006/relationships}'
CELL = re.compile(r'([A-Z]{1,3})([1-9][0-9]{0,6})\Z')
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')
ACTOR = 'Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC'

def point(ref):
    m=CELL.fullmatch(ref)
    if not m: raise ValueError(f'invalid cell address {ref!r}')
    col=0
    for x in m[1]: col=26*col+ord(x)-64
    row=int(m[2])
    if col>16384 or row>1048576: raise ValueError('cell address exceeds Excel bounds')
    return row,col

def name(r,c):
    x=''
    while c:
        c,m=divmod(c-1,26)
        x=chr(65+m)+x
    return f'{x}{r}'

def bounds(a):
    points=a.upper().split(':')
    if len(points)!=2: raise ValueError('use one explicit rectangular range, such as A1:C8')
    r,c=point(points[0]); t,u=point(points[1])
    if r>t or c>u: raise ValueError('range endpoints are reversed')
    return r,c,t,u

def overlap(a,b):
    return max(a[0],b[0])<=min(a[2],b[2]) and max(a[1],b[1])<=min(a[3],b[3])

def contained(a,b):
    return b[0]<=a[0]<=a[2]<=b[2] and b[1]<=a[1]<=a[3]<=b[3]

def read_xml(z,path):
    info=z.getinfo(path)
    if info.file_size>4*1024*1024: raise ValueError('worksheet XML exceeds size limit')
    txt=z.read(info).decode('utf-8-sig')
    if re.search(r'<!\s*(?:DOCTYPE|ENTITY)\b',txt,re.I): raise ValueError('DTD and entity declarations are not supported')
    return ET.fromstring(txt)

def string(value):
    return ''.join(x.text or '' for x in value.findall(MAIN+'t')+value.findall(MAIN+'r/'+MAIN+'t'))

def selected(z,sheet_name):
    w=read_xml(z,'xl/workbook.xml')
    rs=read_xml(z,'xl/_rels/workbook.xml.rels')
    sheets=[x for x in w.findall(MAIN+'sheets/'+MAIN+'sheet') if x.get('name')==sheet_name]
    if len(sheets)!=1 or sheets[0].get('state','visible')!='visible':
        raise ValueError('choose the exact name of a visible worksheet')
    rid=sheets[0].get(DOC+'id')
    relationships=[x for x in rs.findall(REL+'Relationship') if x.get('Id')==rid]
    if (len(relationships)!=1 or relationships[0].get('Type')!=DOC[1:-1]+'/worksheet'
            or relationships[0].get('TargetMode','Internal')!='Internal'):
        raise ValueError('worksheet relationship is not a local worksheet')
    target=relationships[0].get('Target','')
    path=target.lstrip('/') if target.startswith('/') else posixpath.join('xl',target)
    if not re.fullmatch(r'xl/worksheets/[A-Za-z0-9_.-]+\.xml',path):
        raise ValueError('unsupported worksheet part name')
    return read_xml(z,path)

def cell_text(cell, shared):
    v=cell.findtext(MAIN+'v')
    typ=cell.get('t','n')
    if cell.find(MAIN+'f') is not None:
        return ('[formula omitted]','formula')
    if typ=='s':
        if v is None or not v.isascii() or not v.isdecimal() or len(v)>8 or int(v)>=len(shared):
            raise ValueError('invalid shared-string index')
        return shared[int(v)],'text'
    if typ=='inlineStr':
        x=cell.find(MAIN+'is')
        return string(x) if x is not None else '', 'text'
    if v is None: return '', 'blank'
    if typ=='b':
        if v not in ('0','1'): raise ValueError('invalid Boolean')
        return ('TRUE' if v=='1' else 'FALSE'),'boolean'
    if typ=='n':
        if len(v)>128 or not NUMBER.fullmatch(v): raise ValueError('invalid numeric cell')
        return v,'number'
    if typ=='e': return '[spreadsheet error]','error'
    if typ in ('str','d'): return v,'text'
    raise ValueError(f'unsupported cell type {typ!r}')

def read_grid(raw, sheet_name, rect):
    r,c,t,u=rect
    with ZipFile(io.BytesIO(raw)) as z:
        todos=z.infolist()
        if (len(todos)>512 or sum(x.file_size for x in todos)>24*1024*1024
                or len(set(z.namelist()))!=len(todos)):
            raise ValueError('workbook exceeds archive budget or repeats member names')
        for x in todos:
            p=x.filename.lower()
            if (x.flag_bits & 1 or '\\' in p or p.startswith('/') or '..' in p.split('/')
                    or p.startswith(('xl/externallinks/','xl/embeddings/')) or 'vbaproject' in p):
                raise ValueError('external, embedded, encrypted or macro-enabled workbook is unsupported')
        sheet=selected(z,sheet_name)
        shared=(read_xml(z,'xl/sharedStrings.xml').findall(MAIN+'si') if 'xl/sharedStrings.xml' in z.namelist() else [])
        strings=[string(x) for x in shared]
        for column in sheet.findall(MAIN+'cols/'+MAIN+'col'):
            if column.get('hidden') in ('1','true') and int(column.get('min'))<=u and int(column.get('max'))>=c:
                raise ValueError('selected range includes a hidden column')
        for row in sheet.findall(MAIN+'sheetData/'+MAIN+'row'):
            if row.get('hidden') in ('1','true') and r<=int(row.get('r'))<=t:
                raise ValueError('selected range includes a hidden row')
        found={}; merges={}
        for x in sheet.findall(MAIN+'sheetData/'+MAIN+'row/'+MAIN+'c'):
            row,col=point(x.get('r',''))
            if not r<=row<=t or not c<=col<=u: continue
            if (row,col) in found: raise ValueError('duplicate worksheet address')
            value,kind=cell_text(x,strings)
            if len(value)>1500: raise ValueError('selected cell exceeds text budget')
            found[row,col]=(value,kind)
        for x in sheet.findall(MAIN+'mergeCells/'+MAIN+'mergeCell'):
            box=bounds(x.get('ref',''))
            if not overlap(rect,box): continue
            if not contained(box,rect): raise ValueError('selection cuts through a merged cell')
            for i in range(box[0],box[2]+1):
                for j in range(box[1],box[3]+1):
                    pos=(i,j)
                    if pos in merges: raise ValueError('overlapping merges')
                    if pos!=box[:2] and found.get(pos,('',None))[0]:
                        raise ValueError('merged cell continuation contains data')
                    merges[pos]=box
        return found,merges

def export(raw,sheet,ref,header_rows,with_row_header,caption):
    if len(raw)>12*1024*1024: raise ValueError('workbook exceeds 12 MiB')
    r,c,t,u=rect=bounds(ref)
    if (t-r+1)*(u-c+1)>5000 or not 1<=header_rows<=min(8,t-r):
        raise ValueError('provide 1 to 8 header rows, a body, and up to 5000 selected cells')
    last=r+header_rows-1
    data,merges=read_grid(raw,sheet,rect)
    anchors={}
    for j in range(r,t+1):
        for i in range(c,u+1):
            box=merges.get((j,i),(j,i,j,i))
            if (j,i)!=box[:2]: continue
            if box[0]<=last<box[2]: raise ValueError('merged cell crosses the header/body boundary')
            if with_row_header and box[0]>last and box[1]==c<box[3]:
                raise ValueError('cell merges row-header and data columns')
            text,kind=data.get((j,i),('', 'blank'))
            h='column' if j<=last else ('row' if with_row_header and i==c else '')
            if h and (not text.strip() or kind in ('error','formula')):
                raise ValueError(f'missing usable header in {name(j,i)}')
            anchors[j,i]=(box,text,h)
    header_anchors={p:cell for p,cell in anchors.items() if cell[2]}
    escaped=lambda s:html.escape(s,quote=True)
    prefix='<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"/><title>'+escaped(caption)+'</title></head><body>\n'
    rows=['<table>','<caption>'+escaped(caption)+'</caption>','<thead>']
    for j in range(r,t+1):
        if j==last+1: rows+=['</thead>','<tbody>']
        rows.append('<tr>')
        for i in range(c,u+1):
            if (j,i) not in anchors: continue
            box,value,h=anchors[j,i]
            tag='th' if h else 'td'
            attrs=[('data-cell',name(j,i))]
            if box[2]>box[0]: attrs.append(('rowspan',str(box[2]-box[0]+1)))
            if box[3]>box[1]: attrs.append(('colspan',str(box[3]-box[1]+1)))
            if h:
                attrs.append(('id','h-'+name(j,i)))
                if box[0]==box[2] and box[1]==box[3]:
                    attrs.append(('scope','col' if h=='column' else 'row'))
            else:
                head=[]
                for pos,(hb,_,hk) in header_anchors.items():
                    if (hk=='column' and max(hb[1],box[1])<=min(hb[3],box[3])
                        or hk=='row' and max(hb[0],box[0])<=min(hb[2],box[2])):
                        head.append('h-'+name(*pos))
                if not head: raise ValueError('body cell has no headers')
                attrs.append(('headers',' '.join(head)))
            attr=''.join(f' {k}="{escaped(v)}"' for k,v in attrs)
            rows.append(f'<{tag}{attr}>{escaped(value)}</{tag}>')
        rows.append('</tr>')
    rows+=['</tbody>','</table>',
           f'<p>Worksheet: {escaped(sheet)}. Range: {escaped(ref.upper())}. Source SHA-256: {hashlib.sha256(raw).hexdigest()}.</p>',
           '<p>'+escaped(ACTOR)+'.</p>','</body></html>']
    return (prefix+'\n'.join(rows)+'\n').encode('utf-8')

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('workbook',type=Path)
    p.add_argument('sheet')
    p.add_argument('cells')
    p.add_argument('output',type=Path)
    p.add_argument('--header-rows',type=int,default=1)
    p.add_argument('--row-header',action='store_true')
    p.add_argument('--caption',required=True)
    a=p.parse_args()
    try:
        if a.workbook.suffix.lower()!='.xlsx' or not a.caption.strip() or len(a.caption)>180:
            raise ValueError('choose an .xlsx workbook and nonempty caption of at most 180 characters')
        with a.workbook.open('rb') as f: raw=f.read(12*1024*1024+1)
        result=export(raw,a.sheet,a.cells,a.header_rows,a.row_header,a.caption)
        with a.output.open('xb') as f: f.write(result)
    except (BadZipFile, ET.ParseError, OSError, KeyError, ValueError, TypeError, RuntimeError) as e:
        print(f'GridWeave: {e}',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__': raise SystemExit(cli())
