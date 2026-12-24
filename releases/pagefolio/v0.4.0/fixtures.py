# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Original inert fictional test inputs, not personal records."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo
from PIL import Image,ImageDraw,ImageFont
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import io
from layout import W,P,A,R
W,P,A,R=[x[1:-1] for x in (W,P,A,R)]
def fixture(d):
 d=Path(d);f={}
 def put(name,files):
  p=d/name
  with ZipFile(p,'w') as z:
   z.writestr(ZipInfo('[Content_Types].xml',(2026,12,24,0,0,0)),'<Types/>')
   for k,v in sorted(files.items()):z.writestr(ZipInfo(k,(2026,12,24,0,0,0)),v)
  return p
 f['docx']=put('report.docx',{'word/document.xml':f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Harbor overview</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Red cell</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Blue cell</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p><w:r><w:t>Last paragraph</w:t></w:r></w:p></w:body></w:document>'})
 f['bad']=put('external.docx',{'word/document.xml':f'<w:document xmlns:w="{W}"><w:body/></w:document>','_rels/.rels':'<Relationships><Relationship Id="x" TargetMode="External" Target="https://example.invalid"/></Relationships>'})
 f['macro']=put('macro.docx',{'word/document.xml':f'<w:document xmlns:w="{W}"><w:body/></w:document>','word/vbaProject.bin':'inert test marker'})
 f['pptx']=put('deck.pptx',{'ppt/presentation.xml':f'<p:presentation xmlns:p="{P}" xmlns:r="{R}"><p:sldIdLst><p:sldId r:id="r2"/><p:sldId r:id="r1"/></p:sldIdLst><p:sldSz cx="1000" cy="1000"/></p:presentation>',
 'ppt/_rels/presentation.xml.rels':'<Relationships><Relationship Id="r1" Target="slides/slide1.xml"/><Relationship Id="r2" Target="slides/slide2.xml"/></Relationships>',
 **{f'ppt/slides/slide{i}.xml':f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:spPr><a:xfrm><a:off x="100" y="200"/><a:ext cx="400" cy="300"/></a:xfrm></p:spPr><p:txBody><a:p><a:r><a:t>{t}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>' for i,t in [(1,'Second slide'),(2,'First slide')]}})
 image=Image.new('RGB',(1000,400),'white');font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',60);draw=ImageDraw.Draw(image)
 draw.text((40,40),'Winter Harbor',font=font,fill='black');draw.text((40,220),'Garden Notes',font=font,fill='black')
 f['png']=d/'scan.png';image.save(f['png'])
 f['pdf']=d/'mixed.pdf';c=canvas.Canvas(str(f['pdf']),pagesize=(700,550),invariant=1)
 c.setFont('Helvetica',18);c.drawString(20,510,'Left column');c.drawString(400,510,'Right column');c.drawImage(ImageReader(image),0,50,width=700,height=280);c.showPage();c.drawString(20,510,'Second page');c.showPage();c.save()
 return f
