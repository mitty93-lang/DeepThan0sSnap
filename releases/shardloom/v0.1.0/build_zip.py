from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import hashlib
root = Path(__file__).resolve().parent
names = ("LICENSE", "NOTICE", "README.md", "build_zip.py", "shardloom.py", "test_shardloom.py")
contents = {n: (root/n).read_bytes() for n in names}
contents["SHA256SUMS"] = "".join(f"{hashlib.sha256(b).hexdigest()}  {n}\n" for n,b in sorted(contents.items())).encode()
with ZipFile(root/"ShardLoom-v0.1.0.zip","w") as z:
    for n,b in sorted(contents.items()):
        zi=ZipInfo(n,(2026,12,13,0,0,0))
        zi.create_system=3
        zi.external_attr=0o100644<<16
        z.writestr(zi,b,compress_type=ZIP_DEFLATED,compresslevel=9)
