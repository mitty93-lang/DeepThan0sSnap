"""Reproduce the TokenMeter ZIP, using only manifest-listed source."""
from pathlib import Path
import hashlib
import sys
from zipfile import ZipFile, ZipInfo

root = Path(__file__).resolve().parent
destination = Path(sys.argv[1]) if len(sys.argv)==2 else root.parent / "DeepThan0sSnap-token-meter-v0.1.0.zip"
checks = (root / "SHA256SUMS").read_bytes()
files = {}
for row in checks.decode().splitlines():
    sha, name = row.split("  ",1)
    if Path(name).name != name or name in files:
        raise ValueError("Invalid package member")
    blob = (root/name).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=sha:
        raise ValueError("Checksum mismatch: " + name)
    files[name] = blob
files["SHA256SUMS"] = checks
with ZipFile(destination,"x") as z:
    for name, blob in sorted(files.items()):
        item = ZipInfo(name, (2026,12,13,0,0,0))
        item.create_system = 3
        item.external_attr = 0o100644 << 16
        z.writestr(item,blob)
print(hashlib.sha256(destination.read_bytes()).hexdigest())
