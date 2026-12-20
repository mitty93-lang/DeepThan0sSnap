# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
"""Rebuild the exact ZIP from the checked source manifest."""
import hashlib
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo

def build(output):
    names=["SHA256SUMS"]
    for line in Path("SHA256SUMS").read_text().splitlines():
        expected,name=line.split("  ",1)
        data=Path(name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=expected:
            raise ValueError(f"Source hash mismatch for {name}")
        names.append(name)
    with ZipFile(output,"w",compression=ZIP_STORED) as archive:
        for name in sorted(names):
            entry=ZipInfo(name,(1980,1,1,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            archive.writestr(entry,Path(name).read_bytes())

if __name__=="__main__":
    build(sys.argv[1])
