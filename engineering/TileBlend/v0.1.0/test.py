# SPDX-License-Identifier: MIT
import json,pathlib,subprocess,sys
p=pathlib.Path(__file__).resolve().parent
for x,y in json.loads((p/'cases.json').read_text()):
 r=subprocess.run([sys.executable,str(p/'main.py')],input=json.dumps(x),capture_output=True,text=True,timeout=10)
 assert 'Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/DeepThan0sSnap' in r.stderr
 if y is None:assert r.returncode==1 and 'Invalid input' in r.stderr
 else:assert r.returncode==0 and json.loads(r.stdout)==y
print(p.name,'PASS')
