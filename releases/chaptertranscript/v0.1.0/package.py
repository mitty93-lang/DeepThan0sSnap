"""Deterministic exact distribution package."""
from pathlib import Path
import hashlib,sys,zipfile
R=Path(__file__).resolve().parent
NAMES=('CITATION.cff', 'EXAMPLE-PACKET.zip', 'EXAMPLE-REPORT.json', 'EXAMPLE.json', 'EXAMPLE.vtt', 'LICENSE-SYNTHICSOFT-ATTRIBUTION', 'NOTICE', 'PROVENANCE.md', 'README.md', 'TEST-RESULTS.md', 'package.py', 'studio.py', 'test_studio.py', 'upstream/CAPTIONDELIVERY-LICENSE', 'upstream/CAPTIONDELIVERY-NOTICE', 'upstream/CAPTIONREVIEW-NOTICE', 'upstream/captiondelivery.py', 'upstream/captionparser.py', 'upstream/delivery-timing.py.txt', 'upstream/review-parser.py.txt')
PINS={'EXAMPLE-PACKET.zip': '669760930a20980e867de8bec91b755c31f1e5e75e7f860196889fe3beda332b', 'EXAMPLE-REPORT.json': '8c878cc46102af8eab5f492905e2e7f2f13161f0fe70d7a7660eb098317aa68c', 'EXAMPLE.json': '8a1219c5f99281abb68ec3966bb3e39895cdcfb0458151dfda49fd88c751094d', 'EXAMPLE.vtt': 'b1543af847239c09c9c019e5ae43a25efe24f8106792e4f0d3a50fc5a903558a', 'LICENSE-SYNTHICSOFT-ATTRIBUTION': 'fb6091f117c5125fa93ed3e0587e6004db5436f581e15bcb5dfa4f28b4f0aa43', 'NOTICE': 'b01c8f9eca50f17440be9dff657a04ba666e26046c10e5977b6094715c81eb2d', 'upstream/CAPTIONDELIVERY-LICENSE': 'e9e9f0854e484bf75a145eabc32c338c54b764276585300014eba9bb39ed46be', 'upstream/CAPTIONDELIVERY-NOTICE': 'af9a5787501db6f955c57760d4bec4d50b0723186b6a5e4c1fb4628f65a7429b', 'upstream/CAPTIONREVIEW-NOTICE': '9d1698aabd913d53c5b2d65c1d01f2078fed07b0d1e10274ad034328e7c50c08', 'upstream/captiondelivery.py': '83ccd4fab5f701df35299e842621fc9d1efbf7e37a0d7a1e97d920afbd5ccc95', 'upstream/captionparser.py': 'e07cb21b0a228fe1812a105b91656df3e1db289617c41a0266595cf86ad8a793', 'upstream/delivery-timing.py.txt': 'f3dc33a398793b3e59c614e1f8cb856ad1cb0f278e07cb1f1bca273ce77d2321', 'upstream/review-parser.py.txt': '0d272a1f43329cdb01bb3f2fb41760f37fb9ffeccae389e054be52d56afa5e1e'}
def sha(b):return hashlib.sha256(b).hexdigest()
def build(dest):
    if dest.exists() or dest.is_symlink() or dest.suffix!=".zip":raise ValueError("fresh ZIP required")
    if len(NAMES)!=len(set(NAMES)) or len(NAMES)!=20 or not set(PINS)<=set(NAMES):raise ValueError("invalid fixed inventory")
    data={}
    for n in NAMES:
        p=R/n
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(R) or any(q.is_symlink() for q in p.parents if q.is_relative_to(R)):raise ValueError("missing or invalid input: "+n)
        b=p.read_bytes()
        if n in PINS and sha(b)!=PINS[n]:raise ValueError("fixed pin mismatch: "+n)
        data[n]=b
    manifest="".join(sha(data[n])+"  "+n+"\n" for n in sorted(data)).encode()
    m=R/"SHA256SUMS"
    if m.is_symlink() or not m.is_file() or not m.resolve().is_relative_to(R):raise ValueError("manifest must be a regular local file")
    if m.read_bytes()!=manifest:raise ValueError("manifest inventory/hash mismatch")
    data["SHA256SUMS"]=manifest
    with zipfile.ZipFile(dest,"x") as z:
        for k,v in sorted(data.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(sha(dest.read_bytes()))
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: package.py new.zip")
    build(Path(sys.argv[1]))
