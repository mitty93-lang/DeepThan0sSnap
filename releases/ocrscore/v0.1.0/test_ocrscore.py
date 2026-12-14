import json
from pathlib import Path
import subprocess
import sys
import unittest
from ocrscore import compare,read_native,scored,unique
NATIVE=Path("native.tsv").read_text()
REF=json.loads(Path("reference.json").read_text())

class Accuracy(unittest.TestCase):
    def test_frozen_native_oracle(self):
        self.assertEqual(read_native(NATIVE),{1:["library","access","monday","morning"]})
        self.assertEqual(compare(read_native(NATIVE),REF)["paired_word_error_rate"],0)
    def test_control_substitution(self):
        r=compare(read_native(NATIVE.replace("MORNING","EVENING")),REF)
        self.assertEqual((r["paired_word_error_rate"],r["substitutions"],r["status"]),(0.25,1,"hold"))
    def test_control_insertion_deletion(self):
        self.assertEqual(scored(["a","b","d"],["a","p","b"]),(2,0,1,1))
    def test_missing_page(self):
        self.assertEqual(compare(read_native(NATIVE),{"2":"other"})["pages"][1]["missing"],"reference")
    def test_duplicate_native(self):
        with self.assertRaises(ValueError): read_native(NATIVE+NATIVE.splitlines()[-1]+"\n")
    def test_duplicate_reference(self):
        with self.assertRaises(ValueError): json.loads('{"1":"a","1":"b"}',object_pairs_hook=unique)
    def test_cli(self):
        r=subprocess.run([sys.executable,"-B","ocrscore.py","native.tsv","reference.json"],capture_output=True)
        self.assertEqual((r.returncode,r.stdout),(0,Path("EXPECTED.json").read_bytes()))
