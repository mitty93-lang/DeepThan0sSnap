import json
from pathlib import Path
import subprocess,sys,unittest
from batchjoin import reconcile
R=Path(__file__).resolve().parent
def read(n):return (R/n).read_bytes()
I=read('input.jsonl');P=read('predictions.jsonl');F=read('failures.jsonl')
class Tests(unittest.TestCase):
    def test_golden(self):
        a=reconcile(I,[('prediction',P),('failure',F)],'item_id')
        self.assertEqual(a['counts'],dict(predicted=2,failed=1,missing=1))
        self.assertEqual([e['input_line'] for e in a['exceptions']],[2,3]);self.assertEqual(a['exceptions'][0]['error_code'],3)
        self.assertEqual(len(a['foreign_keys']),1)
        for secret in ('illustrative error detail','sample A','example','fourth'):
            self.assertNotIn(secret,json.dumps(a))
    def test_duplicate_across_shards(self):
        a=reconcile(I,[('prediction',P),('prediction',P)],'item_id')
        self.assertEqual(a['counts']['duplicate_or_conflicting_output'],2)
        self.assertEqual(a['foreign_keys'][0]['records'],2)
    def test_integer_and_string_keys_are_distinct(self):
        a=reconcile(b'{"id":1}\n{"id":"1"}\n',[('prediction',b'{"key":1,"prediction":0}\n')],'id')
        self.assertEqual(a['counts'],{'missing':1,'predicted':1})
    def test_input_and_error_invalid(self):
        for x in (I+I,b'{"item_id":null}',b'{"item_id":1,"item_id":2}',b'{"item_id":1,"v":NaN}',I+b'\n'):
            with self.assertRaises(ValueError):reconcile(x,[('prediction',P)],'item_id')
        for x in (b'{"key":"a","error":{"code":0}}', b'{"key":"a","error":{"code":true}}'):
            with self.assertRaises(ValueError):reconcile(I,[('failure',x)],'item_id')
    def test_order_independent_counts(self):
        a=reconcile(I,[('prediction',P)],'item_id')
        b=reconcile(I,[('prediction',b'\n'.join(reversed(P.splitlines())))],'item_id')
        self.assertEqual(a['counts'],b['counts'])
    def test_cli(self):
        cmd=[sys.executable,str(R/'batchjoin.py'),str(R/'input.jsonl'),'--key','item_id','--predictions',str(R/'predictions.jsonl'),'--failures',str(R/'failures.jsonl')]
        a=subprocess.run(cmd,capture_output=True)
        self.assertEqual((a.returncode,a.stdout),(1,read('EXPECTED.json')))
        a=subprocess.run(cmd[:3],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
