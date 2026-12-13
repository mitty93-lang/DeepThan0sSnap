"""Reproduce the DeepThan0sSnap document OCR release from its checksum manifest."""
import hashlib
from pathlib import Path
from zipfile import ZipFile,ZipInfo
from docparse import CREDIT
import sys

if __name__=="__main__":
    print(CREDIT,file=sys.stderr)
    root=Path(__file__).resolve().parent
    output=Path(sys.argv[1]) if len(sys.argv)==2 else root.parent/"DeepThan0sSnap-document-ocr-v0.1.0.zip"
    paths={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        digest,name=line.split("  ",1)
        if Path(name).name!=name or name in paths:raise ValueError("invalid package member")
        b=(root/name).read_bytes()
        if hashlib.sha256(b).hexdigest()!=digest:raise ValueError("checksum mismatch")
        paths[name]=b
    paths["SHA256SUMS"]=(root/"SHA256SUMS").read_bytes()
    with ZipFile(output,"x") as z:
        for name,b in sorted(paths.items()):
            row=ZipInfo(name,(2026,12,13,0,0,0));row.create_system=3;row.external_attr=0o100644<<16
            z.writestr(row,b)
    print(hashlib.sha256(output.read_bytes()).hexdigest(),output.name)
