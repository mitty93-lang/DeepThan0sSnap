import hashlib,json,sys,subprocess,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
m=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else D/'citeharbor.py'
def call(*args):return subprocess.check_output([sys.executable,'-B',str(m),*map(str,args)])
with tempfile.TemporaryDirectory() as work:
 p=Path(work);a=p/'initial'
 call('build',a,D/'archival/nasa-history.txt',D/'archival/nasa-goddard.csv')
 rows=[]
 for q,status,answer in json.loads((D/'archival/frozen.json').read_bytes()):
  r=json.loads(call('ask',a,q))
  for c in r['citations']:
   assert hashlib.sha256((D/'archival'/c['source']).read_bytes()).hexdigest()==c['source_sha256']
  rows.append(dict(question=q,expected_status=status,expected_answer=answer,actual=r,correct=(status,answer)==(r['status'],r['answer'])))
 if len(sys.argv)==1:
  q='What was the Apollo 11 lunar landing date?'
  f=p/'synthetic-erratum.txt';f.write_text('Apollo 11 lunar landing date: July 21, 1969\n')
  b=p/'conflict';call('update',a,b,f);assert json.loads(call('ask',b,q))['status']=='conflicting_evidence'
  c=p/'deleted';call('update',a,c,'--delete','nasa-history.txt');assert json.loads(call('ask',c,rows[0]['question']))['status']=='no_evidence'
  d=p/'restored';call('restore',a,d);assert d.read_bytes()==a.read_bytes()
  assert json.loads(call('ask',d,rows[0]['question']))['answer']==rows[0]['expected_answer']
 print(json.dumps(dict(matches=sum(x['correct'] for x in rows),total=len(rows),rows=rows),indent=2))
