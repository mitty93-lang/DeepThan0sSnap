# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import hashlib,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
files=['README.md','NOTICE','CITATION.cff','PROVENANCE.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','verification.json','layout.py','fixtures.py','test_layout.py','demo.py','package_release.py']
files+=['legacy/'+n for n in ('office.py','folio.py','pagefolio.py','check.py','office_check.py','app_check.py','README.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','SHA256SUMS.legacy')]
data={n:(root/n).read_bytes() for n in files}
data['SHA256SUMS']=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in sorted(data.items())).encode()
with zipfile.ZipFile(sys.argv[1],'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for n,b in sorted(data.items()):
  info=zipfile.ZipInfo(n,(2026,12,24,0,0,0));info.external_attr=0o100644<<16
  z.writestr(info,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
