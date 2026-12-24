from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json,subprocess,sys,tempfile,urllib.request,urllib.parse,re
from PIL import Image,ImageDraw,ImageFont
from check import pdf
W="http://schemas.openxmlformats.org/wordprocessingml/2006/main";P="http://schemas.openxmlformats.org/presentationml/2006/main";A="http://schemas.openxmlformats.org/drawingml/2006/main";R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
with tempfile.TemporaryDirectory() as td:
    d=Path(td);doc=d/"doc.docx";deck=d/"deck.pptx";bad=d/"bad.docx"
    def create(path,files):
        with ZipFile(path,"w") as z:
            z.writestr("[Content_Types].xml","<Types/>")
            for k,v in files.items():z.writestr(k,v)
    word=f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Harbor document</w:t></w:r></w:p><w:p><w:r><w:t>Second section</w:t></w:r></w:p></w:body></w:document>'
    create(doc,{"word/document.xml":word})
    create(bad,{"word/document.xml":word,"_rels/.rels":'<Relationships><Relationship Id="x" TargetMode="External" Target="https://example.invalid"/></Relationships>'})
    create(deck,{"ppt/presentation.xml":f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst><p:sldId r:id="r2"/><p:sldId r:id="r1"/></p:sldIdLst><p:sldSz cx="1000" cy="1000"/></p:presentation>',
                 "ppt/_rels/presentation.xml.rels":'<Relationships><Relationship Id="r1" Target="slides/slide1.xml"/><Relationship Id="r2" Target="slides/slide2.xml"/></Relationships>',
                 **{f"ppt/slides/slide{i}.xml":f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:spPr><a:xfrm><a:off x="100" y="200"/><a:ext cx="400" cy="300"/></a:xfrm></p:spPr><p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>' for i,text in [(1,"Last slide"),(2,"Harbor slide")]}})
    # Generate a genuine mixed PDF by combining an image and actual embedded text in one PDF via existing installed reportlab.
    from reportlab.pdfgen import canvas
    from reportlab.lib.utils import ImageReader
    mixed=d/"mixed.pdf";image=Image.new("RGB",(700,160),"white")
    ImageDraw.Draw(image).text((10,20),"Winter Harbor",font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",55),fill="black")
    c=canvas.Canvas(str(mixed),pagesize=(700,400));c.drawString(20,360,"Embedded heading");c.drawImage(ImageReader(image),0,100,width=700,height=160);c.save()
    db=d/"app.sqlite";s=subprocess.Popen([sys.executable,"-B","folio.py","--db",str(db)],stdout=subprocess.PIPE,text=True)
    url="http://127.0.0.1:"+str(json.loads(s.stdout.readline())["port"])
    try:
        def get(path):return urllib.request.urlopen(url+path,timeout=50).read().decode()
        def post(path,kv):return urllib.request.urlopen(urllib.request.Request(url+path,data=urllib.parse.urlencode(kv).encode()),timeout=100).read().decode()
        tok=re.search('name=token value="([^"]+)"',get("/")).group(1)
        h=lambda p:sha256(p.read_bytes()).hexdigest()
        for path in (doc,deck,mixed):assert "Saved." in post("/import",dict(token=tok,path=path,pin=h(path),title=path.stem))
        try:post("/import",dict(token=tok,path=bad,pin=h(bad),title="bad"));raise AssertionError()
        except urllib.error.HTTPError as e:assert e.code==400
        lookup=lambda q:json.loads(get("/answer?q="+urllib.parse.quote(q)))
        a=lookup("Harbor slide");assert a["answers"][0]["section"]==1 and a["answers"][0]["regions"]==[[.1,.2,.5,.5]]*2
        assert lookup("Harbor document")["answers"][0]["method"]=="docx-paragraphs"
        assert lookup("Winter Harbor")["answers"][0]["method"]=="mixed"
        assert lookup("Embedded heading")["status"]=="exact-extractive"
        assert lookup("unsupported fake question")["status"]=="unsupported"
        post("/note",dict(token=tok,doc=h(deck),page=1,start=0,end=2,note="Review exact slide"))
        assert json.loads(get("/export.json"))[0]["words"][0]["shape"]==1
    finally:s.terminate();s.wait(10)
    print("PASS: DOCX paragraph order, PPTX presentation order/shape bounds, native mixed-PDF OCR + embedded text, local evidence Q&A/unsupported, annotations/export, external relationship rejected")
