"""Build an original tiny EPUB fixture with independently declared reorder."""
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
C='<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OPS/main.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
O='<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Library route</dc:title><dc:identifier id="id">urn:bookspine:example</dc:identifier><dc:language>en</dc:language><meta property="dcterms:modified">2026-12-15T00:00:00Z</meta></metadata><manifest><item id="west" href="west.xhtml" media-type="application/xhtml+xml"/><item id="east" href="east.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="west"/><itemref idref="nav" linear="no"/><itemref idref="east"/></spine></package>'
def chapter(title,body):
    return f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>{title}</title></head><body>{body}</body></html>'
with ZipFile('library.epub','w') as z:
    z.writestr(ZipInfo('mimetype'),b'application/epub+zip')
    for name,source in [('META-INF/container.xml',C),('OPS/main.opf',O),('OPS/east.xhtml',chapter('East','<h1>East</h1><p>Café &amp; reading.</p>')),('OPS/nav.xhtml',chapter('Contents','<nav xmlns:epub="http://www.idpf.org/2007/ops" epub:type="toc"><ol><li><a href="west.xhtml">West</a></li><li><a href="east.xhtml">East</a></li></ol></nav>')),('OPS/west.xhtml',chapter('West','<h1>West</h1><p>Plan the <em>west</em> visit.</p><script>undisplayed_script()</script>'))]:
        z.writestr(ZipInfo(name),source.encode(),compress_type=ZIP_DEFLATED,compresslevel=9)
