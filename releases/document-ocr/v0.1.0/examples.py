"""Generate original, non-sensitive DeepThan0sSnap DS-CAP-05-03 fixtures."""
import argparse
from pathlib import Path
import sys
from zipfile import ZipFile
from PIL import Image,ImageDraw,ImageFont
from docparse import CREDIT

W="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
P="http://schemas.openxmlformats.org/presentationml/2006/main"
A="http://schemas.openxmlformats.org/drawingml/2006/main"
S="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
K="http://schemas.openxmlformats.org/package/2006/relationships"


def native_pdf(path):
    stream=b"BT /F1 24 Tf 60 720 Td (NATIVE SAMPLE TEXT) Tj ET\n"
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",
             b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
             b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
             b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
             b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"endstream"]
    out=bytearray(b"%PDF-1.4\n");offsets=[]
    for i,obj in enumerate(objects,1):
        offsets.append(len(out));out.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(out);out.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    out.extend("".join(f"{offset:010d} 00000 n \n" for offset in offsets).encode())
    out.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(out)


def zipdocs(root):
    with ZipFile(root/"word.docx","x") as z:
        z.writestr("word/document.xml",f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Original word sample</w:t></w:r></w:p></w:body></w:document>')
    with ZipFile(root/"slides.pptx","x") as z:
        z.writestr("ppt/presentation.xml",f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst><p:sldId r:id="r1"/><p:sldId r:id="r2"/></p:sldIdLst></p:presentation>')
        z.writestr("ppt/_rels/presentation.xml.rels",f'<Relationships xmlns="{K}"><Relationship Id="r1" Target="slides/slide2.xml"/><Relationship Id="r2" Target="slides/slide1.xml"/></Relationships>')
        for i in (1,2):
            z.writestr(f"ppt/slides/slide{i}.xml",f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><a:p><a:r><a:t>Original slide {i}</a:t></a:r></a:p></p:sld>')
    with ZipFile(root/"sheet.xlsx","x") as z:
        z.writestr("xl/workbook.xml",f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets><sheet name="Example" r:id="r1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{K}"><Relationship Id="r1" Target="/xl/worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml",f'<sst xmlns="{S}"><si><t>Original shared text</t></si></sst>')
        z.writestr("xl/worksheets/sheet1.xml",f'<worksheet xmlns="{S}"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>Inline text</t></is></c><c r="C1"><f>1+2</f><v>3</v></c></row></sheetData></worksheet>')


def fixtures(root):
    root.mkdir(exist_ok=False)
    native_pdf(root/"native.pdf")
    im=Image.new("RGB",(1200,420),"white")
    ImageDraw.Draw(im).text((100,140),"SCAN SAMPLE TEXT",font=ImageFont.load_default(size=72),fill="black")
    im.save(root/"scan.png")
    im.save(root/"scan.jpg",quality=95)
    im.save(root/"scan.pdf","PDF",resolution=140)
    im.save(root/"scan.tiff",save_all=True,append_images=[im])
    zipdocs(root)


if __name__=="__main__":
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path)
    fixtures(p.parse_args().output)
