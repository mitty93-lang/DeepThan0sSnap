import unittest,json,subprocess,sys
from pathlib import Path
from retentionclock import evaluate
D=Path(__file__).parent
def row(**a):
 return {"id":"r","completed":"2028-02-28","retention_days":2,"hold":False}|a
def run(*a):
 return evaluate({"as_of":"2028-03-01","records":list(a)})["records"]
class Test(unittest.TestCase):
 def test_leap_oracle(self): self.assertEqual(run(row())[0],{"id":"r","review_on":"2028-03-01","state":"review_due"})
 def test_hold_precedes_due(self): self.assertEqual(run(row(hold=True))[0]["state"],"hold")
 def test_early(self): self.assertEqual(run(row(retention_days=3))[0]["state"],"not_due")
 def test_zero(self): self.assertEqual(run(row(retention_days=0))[0]["review_on"],"2028-02-28")
 def test_faults(self):
  for a in (row(retention_days=True),row(completed="2028-03-02"),row(hold=0)):
   with self.assertRaises(ValueError):run(a)
  with self.assertRaises(ValueError): run(row(),row())
 def test_cli(self):
  b=subprocess.check_output([sys.executable,str(D/"retentionclock.py"),str(D/"example.json")])
  self.assertEqual(json.loads(b),json.loads((D/"EXPECTED.json").read_text()))
