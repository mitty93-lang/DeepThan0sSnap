import json
from pathlib import Path
import subprocess
import sys
import unittest
from contractcast import schema,convert_csv,unique
C=json.loads(Path("contract.json").read_text())
class Cast(unittest.TestCase):
    def test_real_quoted_and_nullable(self):
        f,_=schema(C)
        r=convert_csv(Path("example.csv").read_text(),f)
        self.assertEqual(r[0],dict(item="Maps, oversize",count=12,labelled=True,note=None))
        self.assertEqual(r[1]["note"],'drawer "B"')
    def test_invalid_boolean(self):
        f,_=schema(C)
        with self.assertRaisesRegex(ValueError,"row 3, column labelled"):
            convert_csv(Path("invalid.csv").read_text(),f)
    def test_integer_not_truncated(self):
        f,_=schema(C)
        with self.assertRaises(ValueError): convert_csv(Path("example.csv").read_text().replace(",12,",",12.5,"),f)
    def test_header_order(self):
        f,_=schema(C)
        with self.assertRaises(ValueError): convert_csv("count,item,labelled,note\n1,x,true,\n",f)
    def test_schema_exact_properties(self):
        _,s=schema(C)
        self.assertFalse(s["additionalProperties"]);self.assertEqual(s["properties"]["note"],{"type":["string","null"]})
    def test_duplicate_contract_json(self):
        with self.assertRaises(ValueError): json.loads('{"a":0,"a":1}',object_pairs_hook=unique)
    def test_cli(self):
        c=subprocess.run([sys.executable,"-B","contractcast.py","contract.json","example.csv"],capture_output=True)
        self.assertEqual((c.returncode,c.stdout),(0,Path("EXPECTED.jsonl").read_bytes()))
