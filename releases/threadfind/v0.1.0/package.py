"""Rebuild this exact version archive from the checksummed source."""
import argparse
import hashlib
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    sums = (root / "SHA256SUMS").read_bytes()
    entries = {"SHA256SUMS": sums}
    for line in sums.decode("ascii").splitlines():
        digest, rel = line.split("  ", 1)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*", rel) or rel in entries or any(p in {".", ".."} for p in rel.split("/")):
            raise ValueError("invalid or duplicate manifest path")
        member = root / rel
        if not member.resolve().is_relative_to(root) or member.is_symlink():
            raise ValueError("archive input cannot leave its release directory")
        data = member.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"digest mismatch: {rel}")
        entries[rel] = data
    with ZipFile(args.output, "x") as archive:
        for rel, data in sorted(entries.items()):
            info = ZipInfo(rel, (2026, 12, 13, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest())

if __name__ == "__main__":
    main()
