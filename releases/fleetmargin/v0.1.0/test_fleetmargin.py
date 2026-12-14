from itertools import product
import json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from fleetmargin import plan
R=Path(__file__).resolve().parent
def sample():return json.loads((R/'example.json').read_text())
class Tests(unittest.TestCase):
    def test_fixture(self):
        r=plan(sample())
        self.assertEqual(r['decision'],'needs_review')
        a={i['instance_type']:i for i in r['counts']}
        self.assertEqual(a['ml.g5.12xlarge']['finding'],'no_quota_input')
        self.assertEqual([a['ml.g5.8xlarge'][k] for k in ('before','overlap','after','margin_at_overlap')],[3,6,4,-1])
    def test_independent_enumeration(self):
        for b,g,o,l in product(range(1,4),range(1,4),range(3),range(8)):
            d=sample();t='ml.g5.8xlarge'
            d.update(blue={t:b},green={t:g},other={t:o},quotas={t:l})
            flags=[{'blue'}]*b+[{'green'}]*g+[{'blue','green'}]*o
            both=len(flags)
            row=plan(d)['counts'][0]
            self.assertEqual([row[k]for k in ('before','overlap','after')],[sum('blue'in x for x in flags),both,sum('green'in x for x in flags)])
            self.assertEqual(row['finding']=='within_limit',both<=l)
    def test_quota_zero_vs_missing(self):
        d=sample();d['quotas']['ml.g5.12xlarge']=0
        self.assertEqual(plan(d)['counts'][0]['margin_at_overlap'],-1)
    def test_no_spurious_unused_quota(self):
        d=sample();d['quotas']['ml.c6.2xlarge']=10
        self.assertNotIn('ml.c6.2xlarge',[i['instance_type'] for i in plan(d)['counts']])
    def test_malformed(self):
        for k,v in [('model_version','*'),('region','west'),('blue',{}),('green',{'ml.g5.8xlarge':True}),('quotas',{'naked':1})]:
            d=sample();d[k]=v
            with self.assertRaises(ValueError):plan(d)
    def test_cli_three_outcomes(self):
        cmd=[sys.executable,str(R/'fleetmargin.py')]
        r=subprocess.run(cmd+[str(R/'example.json')],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(1,(R/'EXPECTED.json').read_bytes()))
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'x';d=sample();d['quotas']={'ml.g5.8xlarge':6,'ml.g5.12xlarge':1};f.write_text(json.dumps(d))
            r=subprocess.run(cmd+[str(f)],capture_output=True)
            self.assertEqual(r.returncode,0)
            f.write_text('{}')
            r=subprocess.run(cmd+[str(f)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''))
