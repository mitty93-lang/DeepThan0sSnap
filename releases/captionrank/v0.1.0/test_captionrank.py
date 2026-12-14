import json,subprocess,sys,unittest
from pathlib import Path
from captionrank import query
raw=Path("example.json").read_bytes()
class Test(unittest.TestCase):
    def test_all_words(self):
        out=query(raw,"botanical maple",20)
        self.assertEqual({h["id"] for h in out["results"]},{"leaf","canopy"})
        self.assertTrue(all(h["credit"] for h in out["results"]))
    def test_weighted_first(self):
        d=[dict(id="a",title="blue boat",caption="other words",tags=[],credit=""),dict(id="b",title="other words",caption="blue boat",tags=[],credit="")]
        out=query(json.dumps(d).encode(),"blue boat",10)
        self.assertEqual([x["id"] for x in out["results"]],["a","b"])
    def test_tie(self):
        d=[dict(id=k,title="café boat",caption="",tags=[],credit="") for k in ("z","a")]
        out=query(json.dumps(d).encode(),"cafe",10)
        self.assertEqual([x["id"] for x in out["results"]],["a","z"])
    def test_punctuation(self):
        self.assertEqual(query(raw,'lake" OR "maple',20)["results"],[])
        self.assertEqual(query(raw,"unknown",1)["results"],[])
    def test_rejections(self):
        for b in (b"{}",b"[{}]",json.dumps([json.loads(raw)[0]]*2).encode()):
            with self.assertRaises(ValueError):query(b,"maple",1)
        with self.assertRaises(ValueError):query(raw,"?!",1)
    def test_cli(self):
        p=subprocess.run([sys.executable,"captionrank.py","example.json","botanical maple","--limit","1"],check=True,capture_output=True,text=True)
        o=json.loads(p.stdout)
        self.assertEqual((o["records"],len(o["results"])),(3,1))
