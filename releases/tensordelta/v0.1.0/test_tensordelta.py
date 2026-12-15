import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent
class Test(unittest.TestCase):
    def run_cli(self,*args,a='before.safetensors',b='after.safetensors'):
        return subprocess.run([sys.executable,'-I',str(ROOT/'tensordelta.py'),str(ROOT/a),str(ROOT/b),*args],capture_output=True,text=True)
    def test_exact(self):
        r=self.run_cli(b='before.safetensors');self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['tensors'][0]['status'],'exact')
    def test_threshold(self):
        r=self.run_cli('--atol','.125');self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['tensors'][0]['changed'],2)
    def test_regression(self):
        r=self.run_cli('--atol','.0625');self.assertEqual(r.returncode,1)
        x=json.loads(r.stdout)['tensors'][0]
        self.assertEqual((x['outside'],x['first_outside_flat_index'],x['max_absolute']),(1,3,.125))
    def test_tolerance(self):
        r=self.run_cli('--rtol','nan');self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'')
    def test_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad';p.write_bytes((ROOT/'after.safetensors').read_bytes()[:-1])
            r=self.run_cli(b=p);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'')
    def test_nonfinite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad';p.write_bytes((ROOT/'after.safetensors').read_bytes()[:-4]+struct.pack('<f',float('nan')))
            r=self.run_cli(b=p);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,'')
    def test_shape_change(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'different';p.write_bytes((ROOT/'after.safetensors').read_bytes().replace(b'[2,2]',b'[4]  '))
            r=self.run_cli(b=p);self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout)['tensors'][0]['status'],'shape_changed')
