import hashlib,json,sys,subprocess,tempfile
from pathlib import Path
d=Path(__file__).resolve().parent
app=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else d/'citeharbor.py'
def run(*argv):return subprocess.check_output([sys.executable,'-B',str(app),*map(str,argv)])
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);idx=p/'index'
 run('build',idx,d/'metrology/nist.csv',d/'metrology/noaa.md')
 results=[]
 for q,status,answer in json.loads((d/'metrology/frozen.json').read_bytes()):
  act=json.loads(run('ask',idx,q))
  for c in act['citations']:
   assert hashlib.sha256((d/'metrology'/c['source']).read_bytes()).hexdigest()==c['source_sha256']
  results.append(dict(question=q,status=status,expected=answer,actual=act,correct=(act['status'],act['answer'])==(status,answer)))
 if len(sys.argv)==1:
  assert all(x['correct'] for x in results)
  q='What is the international foot in meters?'
  altered=p/'counterfactual.txt';altered.write_text('International foot length meter conversion: 0.40 m\n')
  c=p/'conflict';run('update',idx,c,altered);assert json.loads(run('ask',c,q))['status']=='conflicting_evidence'
  deleted=p/'deleted';restored=p/'restored'
  run('update',idx,deleted,'--delete','nist.csv')
  assert json.loads(run('ask',deleted,q))['status']=='no_evidence'
  run('restore',idx,restored);assert idx.read_bytes()==restored.read_bytes()
  assert json.loads(run('ask',restored,q))['answer']=='0.3048 m'
 print(json.dumps(dict(matches=sum(x['correct'] for x in results),total=len(results),results=results),indent=2))
