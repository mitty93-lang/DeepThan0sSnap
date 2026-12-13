"""Rebuild a PanelQuilt release ZIP from its SHA-256 manifest."""
from pathlib import Path
import hashlib
import sys
from zipfile import ZipFile, ZipInfo

def package(root, target):
    manifest = root / "SHA256SUMS"
    files = {}
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ", 1)
        if Path(name).name != name or name in ("", ".", "..", "SHA256SUMS") or name in files:
            raise ValueError("Invalid member.")
        value = (root / name).read_bytes()
        if hashlib.sha256(value).hexdigest() != digest:
            raise ValueError("Checksum mismatch: " + name)
        files[name] = value
    files["SHA256SUMS"] = manifest.read_bytes()
    with ZipFile(target, "x") as z:
        for name, content in sorted(files.items()):
            info = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content)
    return hashlib.sha256(target.read_bytes()).hexdigest()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Use: python package.py /path/to/new.zip")
    print(package(Path(__file__).resolve().parent, Path(sys.argv[1])))
