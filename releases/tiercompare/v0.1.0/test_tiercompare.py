import json,subprocess,sys,unittest
from pathlib import Path
from tiercompare import run
R=Path(__file__).resolve().parent
def fixture():return json.loads((R/'example.json').read_bytes())
class Tests(unittest.TestCase):
 def test_exact_fixture(self):
  a=run(fixture())
  self.assertEqual((a['both_successful'],a['paired_delta_p50_ms']),(2,-80))
  self.assertEqual(a['arm_statistics']['serverless']['p95_ms'],320)
  self.assertEqual(len(a['failures']),1)
 def test_rate_oracle(self):
  a=run(fixture())['arm_statistics']['dedicated']
  self.assertEqual(a['aggregate_tokens_per_second'],'4400/39')
 def test_input_order_unimportant(self):
  a=fixture();b=fixture();b['dedicated'].reverse()
  self.assertEqual(run(a),run(b))
 def test_fails_on_different_cohorts(self):
  for change in ('case','model_snapshot','request_hash'):
   d=fixture();d['serverless'][0][change]='b'*64
   with self.assertRaises(ValueError):run(d)
 def test_no_match_success_stats_null(self):
  d=fixture()
  for t in d['dedicated']:t.update(status=500,output_tokens=None)
  self.assertEqual(run(d)['arm_statistics'],dict(serverless=None,dedicated=None))
 def test_cli(self):
  c=[sys.executable,str(R/'tiercompare.py')]
  a=subprocess.run(c+[str(R/'example.json')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(1,(R/'EXPECTED.json').read_bytes()))
  a=subprocess.run(c+[str(R/'missing')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
