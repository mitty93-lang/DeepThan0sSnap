import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from fixture import create
from tensormanifest import inspect,shard_file

HERE=Path(__file__).parent

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"fixture"
        create(self.root)
        self.idx=self.root/"index.json"
    def test_independent_reference(self):
        r=inspect(self.root,self.idx,True)
        self.assertTrue(r["matches"])
        self.assertEqual((r["tensor_count"],r["payload_bytes"]),(3,struct.calcsize("<ffh")))
        self.assertEqual(r["shards"][1]["elements"],1)
        for a in r["shards"]:
            self.assertEqual(a["sha256"],hashlib.sha256((self.root/a["file"]).read_bytes()).hexdigest())
    def test_index_disagreement(self):
        p=json.loads(self.idx.read_text())
        p["weight_map"]["vector"]="b.safetensors"
        p["weight_map"]["keep-a"]="a.safetensors"
        p["metadata"]["total_size"]=11
        self.idx.write_text(json.dumps(p))
        p=inspect(self.root,self.idx)
        self.assertEqual({r["reason"] for r in p["problems"]},{"index_names_missing_tensor","wrong_shard","index_total_size_mismatch"})
    def test_truncation(self):
        p=self.root/"a.safetensors"
        p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError,"length disagree"):
            shard_file(p)
    def test_unindexed_payload(self):
        p=self.root/"a.safetensors"
        p.write_bytes(p.read_bytes()+b"\x00")
        with self.assertRaisesRegex(ValueError,"unindexed"):
            shard_file(p)
    def test_duplicate_tensor(self):
        (self.root/"b.safetensors").write_bytes((self.root/"a.safetensors").read_bytes())
        with self.assertRaisesRegex(ValueError,"multiple shards"):
            inspect(self.root)
    def test_exact_cli(self):
        out=subprocess.check_output([sys.executable,str(HERE/"tensormanifest.py"),str(self.root),"--index",str(self.idx),"--hash"])
        self.assertEqual(json.loads(out),json.loads((HERE/"EXPECTED.json").read_text()))

if __name__=="__main__":
    unittest.main()
