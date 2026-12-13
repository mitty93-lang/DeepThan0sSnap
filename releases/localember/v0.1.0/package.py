"""Build a repeatable LocalEmber ZIP from the manifest."""
from pathlib import Path
from zipfile import ZipFile,ZipInfo
import hashlib
import sys
root=Path(__file__).parent
m=(root/'SHA256SUMS').read_bytes()
files={'SHA256SUMS':m}
for l in m.decode().splitlines():
    d,n=l.split('  ',1)
    if Path(n).name!=n or n in files: raise ValueError('Invalid manifest')
    b=(root/n).read_bytes()
    if hashlib.sha256(b).hexdigest()!=d: raise ValueError('Checksum mismatch')
    files[n]=b
with ZipFile(sys.argv[1],'x') as z:
    for n,b in sorted(files.items()):
        o=ZipInfo(n,(2026,12,13,0,0,0));o.create_system=3;o.external_attr=0o100644<<16;z.writestr(o,b)
