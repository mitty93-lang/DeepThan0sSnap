from pathlib import Path
import subprocess,sys,unittest,json,hashlib
from usagefence import verify
R=Path(__file__).resolve().parent;E=(R/'eligibility.json').read_bytes();C=(R/'candidate.json').read_bytes();S=(R/'ELIGIBILITY-PIN.txt').read_text().strip()
def raw(d):return json.dumps(d).encode()
class Tests(unittest.TestCase):
 def test_fixture(self):
  a=verify(E,C,S)
  self.assertEqual([r['codes']for r in a['findings']],[['subject_cross_split'],['content_cross_split','subject_cross_split'],['content_cross_split'],['no_current_eligibility']])
  self.assertNotIn('unit-1',str(a));self.assertNotIn('rec-a',str(a))
 def test_withdrawn_and_consistent(self):
  d=json.loads(C);d['records']=d['records'][:1]
  self.assertEqual(verify(E,raw(d),S)['review_rows'],0)
  e=raw({'eligible':{}})
  self.assertEqual(verify(e,raw(d),hashlib.sha256(e).hexdigest())['findings'][0]['codes'],['no_current_eligibility'])
 def test_swapped_proof_and_duplicates(self):
  d=json.loads(C);d['records']=d['records'][:1]*2;d['records'][0]['content_sha256']='f'*64
  self.assertEqual(verify(E,raw(d),S)['findings'][0]['codes'],['content_digest_mismatch','duplicate_record'])
 def test_pinned_bytes(self):
  for e,p in ((E+b' ',S),(E,'0'*64),(E,'')):
   with self.assertRaisesRegex(ValueError,'digest'):verify(e,C,p)
 def test_invalid(self):
  d=json.loads(C);d['records'][0]['text']='not accepted'
  with self.assertRaises(ValueError):verify(E,raw(d),S)
  with self.assertRaises(ValueError):verify(E,b'{"records":[],"records":[]}',S)
 def test_cli(self):
  c=[sys.executable,str(R/'usagefence.py'),str(R/'eligibility.json'),str(R/'candidate.json'),'--eligibility-sha256']
  r=subprocess.run(c+[S],capture_output=True);self.assertEqual((r.returncode,r.stdout),(1,(R/'EXPECTED.json').read_bytes()))
  r=subprocess.run(c+['000'],capture_output=True);self.assertEqual((r.returncode,r.stdout),(2,b''))
