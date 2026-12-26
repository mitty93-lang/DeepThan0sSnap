# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
import json,subprocess,sys
from pathlib import Path
for value,want in json.loads(Path('cases.json').read_text()):
    p=subprocess.run([sys.executable,'main.py'],input=json.dumps(value),text=True,capture_output=True,timeout=10)
    assert 'Adam Joseph Rivers' in p.stderr
    if want is None: assert p.returncode==2 and not p.stdout
    else: assert p.returncode==0 and json.loads(p.stdout)==want,(p.stdout,p.stderr)
print('3 CLI fixtures passed')
