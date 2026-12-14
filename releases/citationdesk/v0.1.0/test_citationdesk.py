import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from citationdesk import review,page
def clone(p):
    for n in ("manifest.json","example-packet.json","example-manifest.json"):(p/n).write_bytes(Path(n).read_bytes())
class Tests(unittest.TestCase):
    def test_batch(self):
        o=review(Path("manifest.json"))
        self.assertFalse(o["ready"]);self.assertTrue(o["packets"][0]["usable"])
        self.assertEqual([(q["id"],q["ready"],len(q["verified_sources"])) for q in o["claims"]],[("museum-label",True,2),("missing-citation-item",False,0)])
    def test_packet_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"example-packet.json";f.write_bytes(f.read_bytes()+b" ")
            o=review(p/"manifest.json");self.assertFalse(o["packets"][0]["usable"]);self.assertEqual(o["claims"][0]["verified_sources"],[])
    def test_duplicates_do_not_boost_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"manifest.json";o=json.loads(f.read_bytes());o["minimum_distinct_revisions"]=2;o["claims"]=[o["claims"][0]]
            o["claims"][0]["citations"]=[["archive","parent-phrase"]]*2;f.write_text(json.dumps(o))
            x=review(f);self.assertFalse(x["ready"]);self.assertEqual(len(x["claims"][0]["verified_sources"]),1)
    def test_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);clone(p);f=p/"manifest.json";o=json.loads(f.read_bytes());o["packets"][0]["lock"]="../manifest.json";f.write_text(json.dumps(o))
            with self.assertRaises(ValueError):review(f)
    def test_html(self):
        h=page(review(Path("manifest.json")))
        self.assertIn("Review required",h);self.assertIn("oldid=12345",h);self.assertNotIn("observatory",h)
    def test_cli(self):
        p=subprocess.run([sys.executable,"citationdesk.py","manifest.json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertEqual(len(json.loads(p.stdout)["claims"]),2)
