from pathlib import Path
import json
import subprocess
import sys
import unittest
from threadfind import search,terms
M=json.loads(Path("manifest.json").read_text())
class Search(unittest.TestCase):
    def test_independent_match(self):
        r=search(M,Path("."),"maps panel","assistant",True)
        self.assertEqual(r["matches"],[dict(thread="public-exhibit",exchange=1,role="assistant",text="The maps are on the glass exhibit panel.")])
    def test_omitted_becomes_no_match(self):
        self.assertEqual(search(M,Path("."),"restricted","any",True)["status"],"no_match")
    def test_metadata_by_default(self):
        self.assertNotIn("text",search(M,Path("."),"maps panel","any",False)["matches"][0])
    def test_filter_role(self):
        self.assertEqual(search(M,Path("."),"maps panel","user",True)["status"],"no_match")
    def test_unicode_tokens(self):
        self.assertEqual(terms("ＣAFÉ map"),{"café","map"})
    def test_unapproved_location_rejected(self):
        with self.assertRaises(ValueError): search({"threads":[dict(id="one",file="../exhibit.json")]},Path("."),"maps","any",False)
    def test_cli(self):
        b=[sys.executable,"-B","threadfind.py"]
        for fixture,q,code in (("manifest.json","maps panel",0),("manifest.json","restricted",1),("bad.json","maps",2)):
            c=subprocess.run(b+[fixture,q],capture_output=True)
            self.assertEqual(c.returncode,code)
