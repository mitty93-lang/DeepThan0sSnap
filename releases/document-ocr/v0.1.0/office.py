"""Bounded text extraction from Office Open XML, without network or Office processes."""
import io
import posixpath
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

WORD="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
PRES="{http://schemas.openxmlformats.org/presentationml/2006/main}"
DRAW="{http://schemas.openxmlformats.org/drawingml/2006/main}"
SHEET="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG="{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_XML=8*1024*1024


def xml(z,name):
    try: record=z.getinfo(name)
    except KeyError as e:raise ValueError("required Office document part is missing") from e
    if record.file_size>MAX_XML:raise ValueError("Office XML part exceeds 8 MiB")
    with z.open(record) as f:b=f.read(MAX_XML+1)
    if len(b)>MAX_XML:raise ValueError("Office XML part exceeds 8 MiB")
    d=b.decode("utf-8-sig")
    if "\x00" in d or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b",d,re.I):
        raise ValueError("Office XML must be UTF-8 without DTDs or entities")
    try:return ET.fromstring(d)
    except ET.ParseError as e:raise ValueError("Office XML could not be parsed") from e


def relationships(z,name,folder,narrow):
    rel={}
    for row in xml(z,name).findall(PKG+"Relationship"):
        if row.get("TargetMode")=="External":continue
        target=row.get("Target","")
        ident=row.get("Id")
        if target.startswith("/"):target=target[1:]
        else:target=posixpath.normpath(folder+"/"+target)
        if re.fullmatch(narrow,target) and ident:
            if ident in rel:raise ValueError("duplicate Office relationship ID")
            rel[ident]=target
    return rel


def paragraphs(doc,ns):
    for p in doc.iter(ns+"p"):
        pieces=[]
        for child in p.iter():
            if child.tag==ns+"t":pieces.append(child.text or "")
            if child.tag==ns+"tab":pieces.append("\t")
            if child.tag==ns+"br":pieces.append("\n")
        yield "".join(pieces)


def word(z,max_units):
    doc=xml(z,"word/document.xml")
    body=doc.find(WORD+"body")
    if body is None:raise ValueError("unsupported Word document body")
    yield 1,"document","\n".join(paragraphs(body,WORD)),{}


def slides(z,max_units):
    pres=xml(z,"ppt/presentation.xml")
    group=pres.find(PRES+"sldIdLst")
    rel=relationships(z,"ppt/_rels/presentation.xml.rels","ppt",r"ppt/slides/slide[0-9]+\.xml")
    ids=[] if group is None else group.findall(PRES+"sldId")
    if not 1<=len(ids)<=max_units:raise ValueError("slide count missing or above selected limit")
    for i,r in enumerate(ids,1):
        target=rel.get(r.get(REL+"id"))
        if not target:raise ValueError("missing slide relationship")
        yield i,"slide","\n".join(paragraphs(xml(z,target),DRAW)),{}


def sheets(z,max_units):
    workbook=xml(z,"xl/workbook.xml")
    group=workbook.find(SHEET+"sheets")
    rel=relationships(z,"xl/_rels/workbook.xml.rels","xl",r"xl/worksheets/sheet[0-9]+\.xml")
    items=[] if group is None else group.findall(SHEET+"sheet")
    if not 1<=len(items)<=max_units:raise ValueError("sheet count missing or above selected limit")
    texts=[]
    if "xl/sharedStrings.xml" in z.namelist():
        texts=["".join(t.text or "" for t in q.iter(SHEET+"t"))
               for q in xml(z,"xl/sharedStrings.xml").findall(SHEET+"si")]
    for i,r in enumerate(items,1):
        target=rel.get(r.get(REL+"id"))
        if not target:raise ValueError("missing sheet relationship")
        lines=io.StringIO();chars=0
        for c in xml(z,target).iter(SHEET+"c"):
            ref=c.get("r","")
            if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}",ref):raise ValueError("invalid sheet cell coordinate")
            v=c.findtext(SHEET+"v");typ=c.get("t")
            if typ=="inlineStr":
                v="".join(t.text or "" for t in c.iter(SHEET+"t"))
            elif typ=="s" and v is not None:
                k=int(v)
                if not 0<=k<len(texts):raise ValueError("shared-string index out of range")
                v=texts[k]
            if v is not None:
                line=ref+": "+v+"\n";chars+=len(line)
                if chars>1024*1024:raise ValueError("worksheet text exceeds 1 MiB")
                lines.write(line)
        yield i,"worksheet",lines.getvalue(),{"sheet_name":r.get("name","")[:128]}


def office(p,suffix,limit):
    with ZipFile(p) as z:
        members=z.infolist()
        if len(members)>2000 or len({x.filename for x in members})!=len(members):
            raise ValueError("Office archive exceeds member limit or contains duplicates")
        if sum(x.file_size for x in members)>160*1024*1024:
            raise ValueError("Office archive exceeds inflated byte limit")
        yield from {".docx":word,".xlsx":sheets,".pptx":slides}[suffix](z,limit)
