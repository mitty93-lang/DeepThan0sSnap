import itertools
import json
from pathlib import Path
import subprocess,sys,tempfile,unittest
from pagebudget import plan
ROOT=Path(__file__).resolve().parent
def data():return json.loads((ROOT/'example.json').read_text())
class Tests(unittest.TestCase):
    def test_known_example(self):
        r=plan(data())
        self.assertEqual((r['bytes_per_block_all_layers'],r['capacity_blocks']),(131072,4))
        self.assertEqual([x['outcome'] for x in r['requests']],['admitted','cache_budget_exceeded','context_limit_exceeded','admitted'])
        self.assertEqual(r['admitted_bytes'],524288)
    def test_independent_byte_count(self):
        d=data()
        d['layout'].update(layers=2,kv_heads=3,head_size=5,head_size_v=4,block_size=2,dtype='float32')
        separate=[list(itertools.product(range(2),range(3),range(2),range(x),range(4))) for x in (5,4)]
        self.assertEqual(plan(d)['bytes_per_block_all_layers'],sum(map(len,separate)))
    def test_boundaries(self):
        d=data();d['layout']['cache_bytes']+=131071
        r=plan(d)
        self.assertEqual((r['capacity_blocks'],r['slack_bytes']),(4,131071))
        self.assertEqual(r['requests'][1]['tail_tokens'],15)
    def test_context_independent_of_cache(self):
        d=data();d['layout']['cache_bytes']=0
        self.assertEqual(plan(d)['requests'][2]['outcome'],'context_limit_exceeded')
    def test_bad_schema_and_types(self):
        for k,v in [('dtype','fp8'),('dtype',[]),('block_size',True),('head_size_v',0),('cache_bytes',-1)]:
            d=data();d['layout'][k]=v
            with self.subTest(k=k,v=v),self.assertRaises(ValueError):plan(d)
        d=data();d['requests'].append(d['requests'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):plan(d)
    def test_10000_inputs(self):
        d=data();d['requests']=[dict(id=f'x{i}',prompt_tokens=1,output_tokens=0) for i in range(10000)]
        self.assertEqual(plan(d)['admitted_blocks'],4)
    def test_cli_and_invalid_no_stdout(self):
        cmd=[sys.executable,str(ROOT/'pagebudget.py')]
        r=subprocess.run(cmd+[str(ROOT/'example.json')],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(1,(ROOT/'EXPECTED.json').read_bytes()))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'ok.json';d=data();d['requests']=d['requests'][:1];p.write_text(json.dumps(d))
            self.assertEqual(subprocess.run(cmd+[str(p)],capture_output=True).returncode,0)
            p.write_text('{"layout":1,"layout":2}')
            r=subprocess.run(cmd+[str(p)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b''))
