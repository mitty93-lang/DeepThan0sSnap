import json,hashlib,subprocess,sys,tempfile
from pathlib import Path
from openpyxl import Workbook
d=Path(__file__).resolve().parent
def run(w,s,c):return subprocess.run([sys.executable,'-B',str(d/'cellline.py'),str(w),s,c],capture_output=True)
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'budget.xlsx'
 w=Workbook();s=w.active;s.title='Summary';d1=w.create_sheet('Line Items')
 d1['A1']=8;d1['A2']=12;d1['B1']='=SUM(A1:A2)';s['B3']="='Line Items'!B1*2";s['C3']='=[another.xlsx]Sheet1!A1+A1'
 s['D1']='=D2';s['D2']='=D1';w.save(p);w.close()
 r=run(p,'Summary','B3');assert r.returncode==0,r.stderr
 a=json.loads(r.stdout);assert a['workbook_sha256']==hashlib.sha256(p.read_bytes()).hexdigest()
 assert [(n['sheet'],n['cell'],n['status']) for n in a['nodes']]==[('Summary','B3','formula'),('Line Items','B1','formula'),('Line Items','A1','input'),('Line Items','A2','input')]
 bad=run(p,'Summary','C3');assert bad.returncode==1 and json.loads(bad.stdout)['nodes'][0]['held']==['nonlocal-or-named-reference']
 cycle=run(p,'Summary','D1');assert cycle.returncode==0 and len(json.loads(cycle.stdout)['nodes'])==2 and json.loads(cycle.stdout)['cycle_detected']
 fail=run(p,'Summary','A9999999');assert fail.returncode==2 and not fail.stdout
 p.write_bytes(b'not a workbook');badfile=run(p,'Summary','B3');assert badfile.returncode==2 and not badfile.stdout
print(json.dumps(dict(exact_nodes=4,cross_sheet=True,external_held=True,cyclic_nodes=2,invalid_coordinate_rejected=True,invalid_zip_rejected=True),sort_keys=True))
