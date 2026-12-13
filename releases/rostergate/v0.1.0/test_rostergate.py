import json
from pathlib import Path
import subprocess
import sys
import unittest
import rostergate as r

ROOT=Path(__file__).parent
AT=r.timestamp('2026-12-13T13:20:00Z')

def files():
    return tuple(r.load(ROOT/f'example-{n}.json') for n in ('plan','state'))

class Tests(unittest.TestCase):
    def test_real_cli(self):
        out=subprocess.check_output([sys.executable,'rostergate.py','example-plan.json','example-state.json','--as-of','2026-12-13T13:20:00Z'])
        self.assertEqual(json.loads(out),r.load(ROOT/'example-output.json'))
        self.assertEqual([t['status'] for t in json.loads(out)['entries']],['completed','ready','scheduled','scheduled'])

    def test_missing_prerequisite(self):
        p,s=files();s['completions']=[]
        self.assertEqual(r.ledger(p,s,AT)['entries'][1]['status'],'awaiting_dependencies')

    def test_material_edit_invalidates_approval(self):
        p,s=files();p['tasks'][1]['label']='Updated scope'
        self.assertEqual(r.ledger(p,s,AT)['entries'][1]['status'],'stale_approval')

    def test_approval_expires_at_boundary(self):
        p,s=files();s['approvals'][1]['expires']=r.format_time(AT)
        self.assertEqual(r.ledger(p,s,AT)['entries'][1]['status'],'inactive_approval')

    def test_no_approval_carryover(self):
        p,s=files()
        d=r.ledger(p,s,r.timestamp('2026-12-13T14:25:00Z'))
        self.assertEqual([a['status'] for a in d['entries']][2:],['needs_approval','needs_approval'])

    def test_self_approval_refused(self):
        p,s=files();s['approvals'][0]['reviewer']='casey'
        with self.assertRaisesRegex(ValueError,'Unauthorized'):r.ledger(p,s,AT)

    def test_cycle(self):
        p,s=files();p['tasks'][0]['dependencies']=['review'];p['tasks'][0]['start']=p['tasks'][1]['start']
        with self.assertRaisesRegex(ValueError,'cycle'):r.ledger(p,s,AT)

    def test_invalid_completion_order(self):
        p,s=files();s['completions']=[dict(task='review',occurrence=1,operator='lena',completed_at=r.format_time(AT),fingerprint=s['approvals'][1]['fingerprint'])]
        with self.assertRaisesRegex(ValueError,'prerequisite'):r.ledger(p,s,AT)

    def test_dependency_has_enough_occurrences(self):
        p,s=files();p['tasks'][0]['count']=1
        with self.assertRaisesRegex(ValueError,'no later'):r.ledger(p,s,AT)

    def test_cli_fault(self):
        p=subprocess.run([sys.executable,'rostergate.py','example-plan.json','example-state.json','--as-of','2026-12-13T13:20:00'],capture_output=True)
        self.assertEqual(p.returncode,2)
        self.assertFalse(p.stdout)

if __name__=='__main__':unittest.main()
