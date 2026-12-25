"""Build exact deterministic Concordance Desk distribution."""
import hashlib,sys,zipfile,re
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
UPSTREAM='bf2a05d15238d437a5b0f434f018390088200940c83c6205d8643a4b5a18ccdb'
OWN={'README.md','PROVENANCE.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','reading_packet.py','demo.py','test_concordance.py','concordance.py','native_demo.py','package.py'}
NATIVE={'layout.py','fixtures.py','legacy/folio.py','legacy/office.py','LICENSE-SYNTHICSOFT-ATTRIBUTION','NOTICE','legacy/LICENSE-SYNTHICSOFT-ATTRIBUTION'}
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(root,name):
 p=PurePosixPath(name)
 if p.is_absolute()or '..'in p.parts or str(p)!=name or '\\'in name:raise ValueError("unsafe manifest name")
 if any(root.joinpath(*p.parts[:i]).is_symlink()for i in range(1,len(p.parts)+1)):raise ValueError("linked manifest member")
 q=root.joinpath(*p.parts)
 if not q.is_file():raise ValueError("missing regular manifest member")
 return q
def parse(b):
 d={}
 for row in b.decode('ascii').splitlines():
  h,n=row.split('  ',1)
  if not re.fullmatch('[0-9a-f]{64}',h)or n in d or n=='SHA256SUMS':raise ValueError("invalid manifest row")
  d[n]=h
 return d
def expected():
 b=regular(ROOT,'upstream/SHA256SUMS').read_bytes()
 if sha(b)!=UPSTREAM:raise ValueError("native manifest mismatch")
 v=parse(b)
 if set(v)!=NATIVE:raise ValueError("native inventory mismatch")
 for n,h in v.items():
  if sha(regular(ROOT,'upstream/'+n).read_bytes())!=h:raise ValueError("native member mismatch")
 for n,h in {'reading_packet.py':'f86ea6ec70bf4581c548303c3c27f418dc8d7dd8eb794f5f50bf9c49dc841ea7','native_demo.py':'8b920546eaa7b172f35aae4e0656cf1170c522bae455e58e6f1dbc04d353fe91'}.items():
  if sha(regular(ROOT,n).read_bytes())!=h:raise ValueError("reading packet source mismatch")
 return OWN|{'upstream/SHA256SUMS'}|{'upstream/'+n for n in NATIVE}
def build(dest):
 raw=regular(ROOT,'SHA256SUMS').read_bytes();v=parse(raw)
 if set(v)!=expected():raise ValueError("distribution inventory mismatch")
 files={'SHA256SUMS':raw}
 for n,h in v.items():
  b=regular(ROOT,n).read_bytes()
  if sha(b)!=h:raise ValueError("stale member hash")
  files[n]=b
 if sha(files['LICENSE-SYNTHICSOFT-ATTRIBUTION'])!='fb6091f117c5125fa93ed3e0587e6004db5436f581e15bcb5dfa4f28b4f0aa43':raise ValueError("canonical rights mismatch")
 with zipfile.ZipFile(dest,'x')as z:
  for n,b in sorted(files.items()):
   i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return sha(Path(dest).read_bytes())
if __name__=='__main__':
 try:
  if len(sys.argv)!=2:raise ValueError("package.py destination.zip")
  print(build(sys.argv[1]))
 except (OSError,ValueError,UnicodeError)as e:raise SystemExit(str(e))
