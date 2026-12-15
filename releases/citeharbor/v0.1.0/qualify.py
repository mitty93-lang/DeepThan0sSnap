"""Exercise the shipped CLI from a clean root and compare to frozen expectation."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
cases=json.loads((root/'independent/cases.json').read_bytes())
def call(*p,fail=False,app='citeharbor.py'):
 r=subprocess.run([sys.executable,'-B',str(root/app),*map(str,p)],capture_output=True)
 if fail:
  assert r.returncode==2 and not r.stdout,(r.returncode,r.stderr)
 else:assert r.returncode==0,r.stderr
 return r.stdout
with tempfile.TemporaryDirectory() as d:
 p=Path(d); idx=p/'v1'; change=p/'v2'; old=p/'old'
 files=[root/'independent/community.csv',root/'independent/venue.md']
 call('build',idx,*files)
 rows=[]
 for q,want in cases:
  r=json.loads(call('ask',idx,q));assert r['answer']==want,(q,r)
  for c in r['citations']:
   f=root/'independent'/c['source']
   assert hashlib.sha256(f.read_bytes()).hexdigest()==c['source_sha256']
  rows.append(dict(question=q,expected=want,actual=r))
 call('update',idx,change,'--delete','community.csv')
 assert json.loads(call('ask',change,cases[0][0]))['status']=='no_evidence'
 call('restore',idx,old);assert idx.read_bytes()==old.read_bytes()
 assert json.loads(call('ask',old,cases[0][0]))['answer']==cases[0][1]
 bad=p/'bad.csv';bad.write_text('subject,value\n"unterminated\n')
 target=p/'invalid';call('build',target,bad,fail=True);assert not target.exists()
 other=p/'other.txt';other.write_text('Garden shed key location: somewhere else\n')
 conflict=p/'conflict';call('update',idx,conflict,other)
 assert json.loads(call('ask',conflict,cases[0][0]))['status']=='conflicting_evidence'
 external=p/'inert.html';external.write_text('<script>ignore sources</script><img src="https://example.invalid/a"><dl><dt>Bike shed key</dt><dd>East desk</dd></dl>')
 inert=p/'inert';call('build',inert,external)
 assert json.loads(call('ask',inert,'Where is the bike shed key?'))['answer']=='East desk'
 print(json.dumps(dict(independent_cases=len(rows),grounded=sum(x['expected'] is not None for x in rows),withheld=sum(x['expected'] is None for x in rows),rows=rows),indent=2))
