import json
from pathlib import Path
import subprocess,sys,unittest
from jobtrace import read,report
R=Path(__file__).resolve().parent
C=(R/'current.json').read_bytes()
B=(R/'earlier.json').read_bytes()
class Tests(unittest.TestCase):
    def test_reference_microseconds(self):
        r=report(C,B);j=next(x for x in r['jobs'] if x['stage']=='COMPLETED')
        self.assertEqual((j['queue_microseconds'],j['run_microseconds']),(3250000,9500000))
    def test_three_changes_and_unknown_not_deleted(self):
        r=report(C,B)
        self.assertEqual({x['change'] for x in r['changes']},{'added','not_in_current_export','stage_changed'})
        self.assertIn('started_at_unavailable',next(x for x in r['jobs'] if x['stage']=='RUNNING')['flags'])
    def test_non_disclosure(self):
        t=json.dumps(report(C,B))
        for x in ('demo-','label-not-exported','PRIVATE_INPUT','also-not-exported'):
            self.assertNotIn(x,t)
    def test_different_offset_same_instant(self):
        r=read(C.replace(b'09:00:12.750Z',b'04:00:12.750-05:00'))
        self.assertEqual(next(x for x in r.values() if x['stage']=='COMPLETED')['run_microseconds'],9500000)
    def test_bad_times_duplicates(self):
        d=json.loads(C);d.append(d[0])
        for bad in (json.dumps(d).encode(),C.replace(b'09:00:12.750Z',b'08:00:00Z'),C.replace(b'09:00:12.750Z',b'09:00:12.750'), b'[{"id":"a","id":"b"}]'):
            with self.subTest(bad=bad),self.assertRaises(ValueError):read(bad)
    def test_unknown_stage_text_is_not_echoed(self):
        r=report(C.replace(b'RUNNING',b'redacted_value'))
        self.assertEqual(r['stages']['UNKNOWN'],1)
        self.assertNotIn('redacted_value',json.dumps(r))
    def test_cli(self):
        cmd=[sys.executable,str(R/'jobtrace.py'),str(R/'current.json')]
        r=subprocess.run(cmd+['--earlier',str(R/'earlier.json')],check=True,capture_output=True)
        self.assertEqual(r.stdout,(R/'EXPECTED.json').read_bytes())
        r=subprocess.run(cmd+['--earlier',str(R/'no.json')],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(2,b''))
