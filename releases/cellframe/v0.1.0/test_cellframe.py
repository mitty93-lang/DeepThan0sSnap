import json,subprocess,sys,unittest
from pathlib import Path
from cellframe import calc
g=json.loads(Path("grid.json").read_text()); t=Path("example.tsv").read_bytes()
class Tests(unittest.TestCase):
    def test_native_table(self):
        self.assertEqual(calc(t,g)["table"],[["Item","Count"],["Apples","42"],["Pears","17"]])
    def test_confidence(self):
        a=calc(t,{**g,"min_confidence":100})
        self.assertEqual(a["table"],[["",""],["",""],["",""]])
        self.assertTrue(all(x["reason"]=="low_confidence" for x in a["review"]))
    def test_crossing(self):
        a=calc(t,{**g,"x_cuts":[0,65,650]})
        self.assertIn("outside_or_crosses_grid",{x["reason"] for x in a["review"]})
    def test_absent_and_bad_grid(self):
        for v in ({**g,"page":2},{**g,"x_cuts":[10,9]},{**g,"x_cuts":[0,True]}):
            with self.assertRaises(ValueError):calc(t,v)
    def test_invalid_header(self):
        with self.assertRaises(ValueError):calc(t.replace(b"level",b"wrong",1),g)
    def test_cli(self):
        p=subprocess.run([sys.executable,"cellframe.py","example.tsv","grid.json"],check=True,capture_output=True,text=True)
        x=json.loads(p.stdout)
        self.assertEqual((x["table"][-1],x["review"]),(["Pears","17"],[]))
