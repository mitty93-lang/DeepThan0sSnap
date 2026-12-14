import json,subprocess,sys,unittest
from pathlib import Path
from quotawindow import model
R=Path(__file__).resolve().parent
def sample():return json.loads((R/'example.json').read_text())
class Tests(unittest.TestCase):
 def test_fixture(self):
  r=model(sample());self.assertEqual(r['pools']['global_standard']['headroom'],-10)
  self.assertEqual(r['pools']['data_zone_standard']['headroom'],200)
  self.assertEqual([x['status'] for x in r['requests']],['fits_model','over_model_limit','fits_model'])
 def test_independent_brute_force_window(self):
  d=sample();d['requests']=[dict(at_second=i//2,deployment='text',input_tokens=(i*17)%70+1)for i in range(300)]
  a=[];seq=[]
  for x in d['requests']:
   t,n=x['at_second'],x['input_tokens'];remaining=80-sum(v for s,v in a if t-60<s)
   seq.append(remaining)
   if n<=remaining:a.append((t,n))
  self.assertEqual([x['available_before']for x in model(d)['requests']],seq)
 def test_all_three_constraints(self):
  for k in ('allocated_tpm','model_ceiling_tpm','declared_active_tpm'):
   d=sample();d['deployments']['text'][k]=20
   self.assertEqual(model(d)['deployment_modeled_input_tpm']['text'],20)
 def test_deployments_independent(self):
  d=sample();d['deployments']['other']=dict(d['deployments']['text']);d['requests'][1]['deployment']='other'
  self.assertEqual(model(d)['rejected'],0)
 def test_malformed(self):
  for field,v in [('at_second',True),('deployment','unknown'),('input_tokens',0)]:
   d=sample();d['requests'][0][field]=v
   with self.assertRaises(ValueError):model(d)
 def test_cli(self):
  c=[sys.executable,str(R/'quotawindow.py')]
  a=subprocess.run(c+[str(R/'example.json')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(1,(R/'EXPECTED.json').read_bytes()))
  a=subprocess.run(c+[str(R/'missing')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
