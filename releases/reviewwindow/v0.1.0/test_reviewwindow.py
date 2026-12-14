from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys
import unittest
from reviewwindow import optimal,make

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def test_independent_bruteforce(self):
        raw=[(0,3,4,"a"),(1,4,0,"b"),(2,5,5,"c"),(3,4,3,"d"),(4,7,6,"e"),(5,7,9,"f"),(7,8,0,"g")]
        for mask in range(128):
            pool=[r for i,r in enumerate(raw) if mask>>i&1]
            valid=[]
            for n in range(len(pool)+1):
                for pick in combinations(pool,n):
                    chosen=sorted(pick,key=lambda r:r[:2])
                    if all(x[1]<=y[0] for x,y in zip(chosen,chosen[1:])):
                        valid.append((sum(x[2] for x in chosen),tuple(x[3] for x in chosen)))
            expected=min(valid,key=lambda r:(-r[0],-len(r[1]),r[1]))
            self.assertEqual(optimal(pool[::-1]),expected)
    def test_greedy_counterexample(self):
        self.assertEqual(optimal([(0,8,7,"long"),(0,4,4,"notes"),(4,8,6,"sample")]),(10,("notes","sample")))
    def test_reason_and_conflicts(self):
        d=json.loads((D/"example.json").read_text())
        r=make(d)
        self.assertEqual(r["proposed_count"],2)
        self.assertEqual(r["excluded"],[{"id":"after","reason":"outside_availability"},{"id":"long","reason":"overlaps_selected_plan","conflicts_with":["notes","sample"]}])
    def test_merge_and_second_reviewer(self):
        d=json.loads((D/"example.json").read_text())
        first=d["availability"][0]
        mid="2027-02-08T11:00:00Z"
        d["availability"]=[first|{"end":mid},first|{"start":mid},first|{"reviewer":"other"}]
        d["appointments"].append(d["appointments"][0]|{"reviewer":"other","id":"parallel"})
        self.assertEqual(make(d)["proposed_priority"],17)
    def test_invalid_clock_or_id(self):
        d=json.loads((D/"example.json").read_text())
        original=d["appointments"][0]
        for change in ({"end":"2027-02-08T09:00:00Z"},{"priority":True},{"id":"notes"},{"start":"2027-02-08T10:00:00+00:00"}):
            d["appointments"][0]=original|change
            with self.assertRaises(ValueError): make(d)
    def test_actual_cli(self):
        out=subprocess.check_output([sys.executable,str(D/"reviewwindow.py"),str(D/"example.json")])
        self.assertEqual(out,(D/"EXPECTED.json").read_bytes())

if __name__=="__main__":
    unittest.main()
