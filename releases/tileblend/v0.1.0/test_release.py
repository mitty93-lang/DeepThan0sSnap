# SPDX-License-Identifier: MIT
import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from main import solve

class ReleaseTests(unittest.TestCase):
    def test_published_cli_cases(self):
        for value, expected in json.loads(Path("cases.json").read_text()):
            proc=subprocess.run([sys.executable,"main.py"],input=json.dumps(value),text=True,
                                capture_output=True,timeout=10)
            self.assertIn("Adam Joseph Rivers",proc.stderr)
            if expected is None:
                self.assertEqual(proc.returncode,1)
                self.assertEqual(proc.stdout,"")
            else:
                self.assertEqual(proc.returncode,0)
                self.assertEqual(json.loads(proc.stdout),expected)

    def test_malformed_json(self):
        proc=subprocess.run([sys.executable,"main.py"],input="{",text=True,capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,1)
        self.assertEqual(proc.stdout,"")

    def test_independent_pixel_oracle(self):
        fixtures=[[0,[3,4,0]], [2,[7,8]], [2,[1]], [4,[255]]]
        for tiles in itertools.permutations(fixtures):
            expected=[]
            for i in range(7):
                values=[row[i-start] for start,row in tiles if start<=i<start+len(row)]
                expected.append(sum(values)/len(values) if values else None)
            self.assertEqual(solve([7,list(tiles)]),expected)

