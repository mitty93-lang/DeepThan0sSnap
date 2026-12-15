import json,subprocess,sys
for value,expected in json.load(open('cases.json')):
    p=subprocess.run([sys.executable,'main.py'],input=json.dumps(value),text=True,capture_output=True,timeout=10)
    assert 'Adam Joseph Rivers' in p.stderr
    if expected is None: assert p.returncode==2 and not p.stdout
    else: assert p.returncode==0 and json.loads(p.stdout)==expected,(value,p.stdout,p.stderr)
print('3 CLI cases passed')
