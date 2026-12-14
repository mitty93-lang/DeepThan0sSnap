import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from shardaudit import review,h,RECEIPT
from example_setup import demo
P=Path(__file__).parent
class Checks(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.top=Path(t.name)
        self.root=self.top/"demo";self.b,self.pin=demo(self.root)
    def test_exact_full_pair(self):
        r=review(self.b,self.pin,self.root)
        self.assertTrue(r["ready"]);self.assertEqual(r["verified_files"],4)
        self.assertEqual(r["index_state"],"verified_mapping")
    def test_same_size_corruption_and_missing(self):
        q=self.root/"shard.safetensors";q.write_bytes(b"-"*q.stat().st_size)
        (self.root/"LICENSE").unlink()
        r=review(self.b,self.pin,self.root);self.assertFalse(r["ready"])
        self.assertIn(dict(file="shard.safetensors",reason="hash_or_size_changed"),r["issues"])
        self.assertIn(dict(file="LICENSE",reason="missing"),r["issues"])
    def test_additional_and_symlink_not_read(self):
        x=self.root/"config.json";x.unlink();x.symlink_to(P/"README.md")
        (self.root/"extra.py").write_text("raise RuntimeError()\n")
        r=review(self.b,self.pin,self.root)
        self.assertIn(dict(file="extra.py",reason="unlisted_entry"),r["issues"])
        self.assertIn(dict(file="config.json",reason="nonregular"),r["issues"])
    def test_index_reference_invalid_even_with_valid_hash(self):
        x=self.top/"wrong";b,p=demo(x,ref="missing.safetensors")
        self.assertEqual(review(b,p,x)["index_state"],"held")
    def test_metadata_claim_remains_bounded(self):
        q=self.top/"meta";b,p=demo(q,mode="metadata")
        self.assertEqual(review(b,p,q)["index_state"],"not_applicable_metadata")
    def test_bad_pin_and_reserved_name(self):
        with self.assertRaisesRegex(ValueError,"receipt digest"):review(self.b,"0"*64,self.root)
        z=json.loads(self.b);z["files"]["CON.txt"]=z["files"].pop("config.json");z["files"]["config.json"]=z["files"]["CON.txt"];z["bytes"]+=z["files"]["config.json"]["size"]
        b=json.dumps(z).encode()
        with self.assertRaisesRegex(ValueError,"unsafe"):review(b,h(b),self.root)
    def test_actual_entrypoint(self):
        x=subprocess.run([sys.executable,"-B",str(P/"shardaudit.py"),str(self.root),str(self.root/RECEIPT),"--receipt-sha256",self.pin],capture_output=True)
        self.assertEqual(x.returncode,0,x.stderr);self.assertTrue(json.loads(x.stdout)["ready"])
