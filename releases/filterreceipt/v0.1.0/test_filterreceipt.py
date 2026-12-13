import json,subprocess,sys,unittest
from pathlib import Path
from filterreceipt import check,unique
R=Path(__file__).resolve().parent
def demo():return json.loads((R/'example.json').read_text())
class Tests(unittest.TestCase):
 def test_fixture(self):
  a=check(demo());self.assertEqual(a['decision'],'content_filter_interruption');self.assertNotIn('placeholder',str(a))
  self.assertEqual(a['choice_filters'][0]['categories'][0]['severity'],'medium')
 def test_error_options(self):
  for code,s,expect in [('content_filter',400,'prompt_blocked'),('internal',500,'other_service_error')]:
   a=check(dict(http_status=s,body=dict(error=dict(code=code,message='secret'))))
   self.assertEqual(a['decision'],expect);self.assertNotIn('secret',str(a))
 def test_missing_and_failed_filter_evidence(self):
  for f in (None,{},dict(error={'code':'failed'})):
   d=demo();d['body']['choices'][0].update(finish_reason='stop',content_filter_results=f)
   self.assertEqual(check(d)['decision'],'incomplete_filter_evidence')
 def test_reported_no_block(self):
  d=demo();d['body']['choices'][0].update(finish_reason='stop',content_filter_results={'violence':{'filtered':False,'severity':'low'}})
  self.assertEqual(check(d)['decision'],'filter_metadata_reviewed')
 def test_invalid_range_and_duplicates(self):
  d=demo();d['body']['choices'][0]['index']=False
  with self.assertRaises(ValueError):check(d)
  with self.assertRaises(ValueError):json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
 def test_cli(self):
  c=[sys.executable,str(R/'filterreceipt.py')]
  a=subprocess.run(c+[str(R/'example.json')],capture_output=True)
  self.assertEqual((a.returncode,a.stdout),(1,(R/'EXPECTED.json').read_bytes()))
  a=subprocess.run(c+[str(R/'absent')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
