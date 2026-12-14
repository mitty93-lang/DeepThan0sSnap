import json,random,subprocess,sys,unittest
from pathlib import Path
from cachewaves import allocate
def ex():return json.loads(Path("example.json").read_bytes())
def go(x):return allocate(json.dumps(x).encode())
class Checks(unittest.TestCase):
    def test_real_planning(self):
        a=go(ex())
        self.assertEqual((a["page_bytes"],a["per_wave_cache_pages"],a["wave_count"],a["planned_requests"]),(131072,4,3,4))
        self.assertEqual(a["held_requests"],[{"id":"oversized","reason":"context_limit_exceeded","required_pages":9}])
        self.assertEqual([w["reserved_pages"] for w in a["waves"]],[4,4,3])
    def test_wave_limit(self):
        x=ex();x["max_waves"]=1
        self.assertEqual([r["reason"] for r in go(x)["held_requests"]].count("declared_wave_limit_reached"),3)
    def test_single_wave_unfit(self):
        x=ex();x["layout"]["cache_bytes"]=131072
        self.assertIn("cannot_fit_single_wave",{r["reason"] for r in go(x)["held_requests"]})
    def test_independent_reservations(self):
        rng=random.Random(63)
        for _ in range(100):
            x=ex();x["requests"]=[dict(id=f"case-{i}",prompt_tokens=rng.randrange(1,129),output_tokens=0) for i in range(20)]
            o=go(x); seen=set(); given={r["id"]:r["prompt_tokens"] for r in x["requests"]}
            for w in o["waves"]:
                self.assertLessEqual(len(w["requests"]),2)
                reserved=sum((given[r["id"]]+15)//16 for r in w["requests"])
                self.assertLessEqual(reserved,4);self.assertEqual(w["reserved_pages"],reserved)
                for r in w["requests"]:
                    self.assertNotIn(r["id"],seen);seen.add(r["id"])
            self.assertEqual(len(seen)+len(o["held_requests"]),20)
    def test_duplicate_rejected(self):
        x=ex();x["requests"].append(x["requests"][0])
        with self.assertRaises(ValueError):go(x)
    def test_cli(self):
        p=subprocess.run([sys.executable,"cachewaves.py","example.json","--csv"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertIn("oversized,,9,context_limit_exceeded",p.stdout)
