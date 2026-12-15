"""Write a complete small original OOXML document package for verification."""
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
P='http://schemas.openxmlformats.org/package/2006/relationships'
T='http://schemas.openxmlformats.org/package/2006/content-types'
parts={
'[Content_Types].xml':f'<Types xmlns="{T}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/></Types>',
'_rels/.rels':f'<Relationships xmlns="{P}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>',
'word/_rels/document.xml.rels':f'<Relationships xmlns="{P}"><Relationship Id="rId1" Type="{R}/footnotes" Target="footnotes.xml"/></Relationships>',
'word/document.xml':f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Café &amp; map.</w:t></w:r><w:r><w:footnoteReference w:id="7"/></w:r></w:p><w:p><w:r><w:t>West reading room.</w:t></w:r><w:r><w:footnoteReference w:id="3"/></w:r></w:p><w:sectPr/></w:body></w:document>',
'word/footnotes.xml':f'<w:footnotes xmlns:w="{W}"><w:footnote w:id="3"><w:p><w:r><w:footnoteRef/></w:r><w:r><w:t>West hours: 09:00.</w:t></w:r></w:p></w:footnote><w:footnote w:id="7"><w:p><w:r><w:footnoteRef/></w:r><w:r><w:t>&lt;Local map &amp; rules&gt;</w:t></w:r></w:p></w:footnote></w:footnotes>'}
with ZipFile('library.docx','w') as z:
 for n,s in sorted(parts.items()):z.writestr(ZipInfo(n),s.encode(),compress_type=ZIP_DEFLATED,compresslevel=9)
