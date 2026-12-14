import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from scanpack import export,process
class Tests(unittest.TestCase):
    def test_real_batch(self):
        o=process(Path("manifest.json"))
        self.assertEqual([r["values"] for r in o["accepted"]],[{"Item":"Apples","Count":42},{"Item":"Pears","Count":17},{"Item":"Plums","Count":15}])
        self.assertEqual(o["held_count"],1)
        self.assertEqual(o["pages"][1]["rows"][1]["reasons"],["Count:not_integer"])
    def test_csv_and_html(self):
        o=process(Path("manifest.json")); self.assertEqual(export(o,"csv").splitlines()[-1],"receipt-B,2,Plums,15")
        h=export(o,"html");self.assertIn("<th scope='col'>Count</th>",h);self.assertNotIn("Limes",h)
    def test_escape(self):
        o={"columns":["X"],"held_count":0,"accepted":[{"page":"P","grid_row":1,"values":{"X":"=1+2<&"}}]}
        self.assertIn("'=1+2",export(o,"csv"));self.assertIn("&lt;&amp;",export(o,"html"))
    def test_header_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for f in ("manifest.json","grid.json","example.tsv","second.tsv"):(p/f).write_bytes(Path(f).read_bytes())
            (p/"example.tsv").write_bytes((p/"example.tsv").read_bytes().replace(b"\tItem\n",b"\tChanged\n"))
            o=process(p/"manifest.json")
            self.assertEqual((o["pages"][0]["status"],len(o["accepted"])),("review_page",1))
    def test_paths(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);o=json.loads(Path("manifest.json").read_bytes());o["pages"][0]["tsv"]="../example.tsv"
            (p/"m.json").write_text(json.dumps(o))
            with self.assertRaises(ValueError):process(p/"m.json")
    def test_cli(self):
        p=subprocess.run([sys.executable,"scanpack.py","manifest.json","--format","csv"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertEqual(len(p.stdout.splitlines()),4)
