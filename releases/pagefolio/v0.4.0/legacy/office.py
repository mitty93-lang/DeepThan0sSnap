"""Bounded local OOXML text and logical layout extraction, no Office execution."""
import io,re,posixpath,zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree as ET
W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
P="{http://schemas.openxmlformats.org/presentationml/2006/main}"
A="{http://schemas.openxmlformats.org/drawingml/2006/main}"
R="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
def extract(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        names=[m.filename for m in members]
        if len(names)>512 or len(set(names))!=len(names) or sum(x.file_size for x in members)>20*1024*1024:
            raise ValueError("Office archive exceeds bounds")
        for m in members:
            name=m.filename
            if (".." in PurePosixPath(name).parts or name.startswith("/") or "\\" in name or m.flag_bits&1
                or m.file_size>4*1024*1024 or (m.compress_size and m.file_size/m.compress_size>200)
                or any(t in name.lower() for t in ("vbaproject","activex","embeddings/","externallinks/"))):
                raise ValueError("Unsafe or unsupported Office member")
        def xml(name):
            data=z.read(name)
            if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():raise ValueError("DTD/entity not supported")
            return ET.fromstring(data)
        for name in names:
            if name.endswith(".rels"):
                rel=xml(name)
                for e in rel:
                    if e.attrib.get("TargetMode","Internal")!="Internal" or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:",e.attrib.get("Target","")):
                        raise ValueError("External relationship held")
        types=z.read("[Content_Types].xml").lower()
        if b"macroenabled" in types:raise ValueError("Macro-capable file held")
        if "word/document.xml" in names and "ppt/presentation.xml" not in names:
            root=xml("word/document.xml");out=[]
            for index,p in enumerate(root.iter(W+"p"),1):
                value="".join(e.text or "" for e in p.iter(W+"t"))
                words=[{"text":v,"box":None,"confidence":None,"channel":"embedded","paragraph":index} for v in value.split()]
                out.extend(words)
            return "docx",[("docx-paragraphs",out)]
        if "ppt/presentation.xml" not in names:raise ValueError("Only DOCX and PPTX supported")
        presentation=xml("ppt/presentation.xml");sz=presentation.find(P+"sldSz")
        if sz is None:raise ValueError("Missing slide size")
        width,height=int(sz.attrib["cx"]),int(sz.attrib["cy"])
        if width<=0 or height<=0:raise ValueError("Invalid slide size")
        rels={e.attrib["Id"]:e.attrib["Target"] for e in xml("ppt/_rels/presentation.xml.rels")}
        out=[]
        for slide in presentation.findall(".//"+P+"sldId"):
            path=posixpath.normpath(posixpath.join("ppt",rels[slide.attrib[R+"id"]]))
            if not re.fullmatch(r"ppt/slides/slide[0-9]+\.xml",path):raise ValueError("Invalid internal slide target")
            tree=xml(path);words=[]
            for i,shape in enumerate(tree.findall(".//"+P+"sp"),1):
                xf=shape.find("./"+P+"spPr/"+A+"xfrm");box=None
                if xf is not None:
                    loc=xf.find(A+"off");size=xf.find(A+"ext")
                    if loc is not None and size is not None:
                        x,y=int(loc.attrib["x"]),int(loc.attrib["y"]);w,h=int(size.attrib["cx"]),int(size.attrib["cy"])
                        if 0<=x<x+w<=width and 0<=y<y+h<=height:box=[x/width,y/height,(x+w)/width,(y+h)/height]
                for j,p in enumerate(shape.iter(A+"p"),1):
                    value="".join(e.text or "" for e in p.iter(A+"t"))
                    words.extend({"text":v,"box":box,"confidence":None,"channel":"embedded","shape":i,"paragraph":j} for v in value.split())
            out.append(("pptx-shapes",words))
        if not 1<=len(out)<=20:raise ValueError("Office slide bound exceeded")
        return "pptx",out
