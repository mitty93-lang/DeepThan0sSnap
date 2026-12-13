import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
import shardloom as s

DATA = {"LICENSE": b"fixture rights", "config.json": b"{}", "model.safetensors": b"fixture weights",
        "model.safetensors.index.json": b'{"weight_map":{"tensor":"model.safetensors"}}'}
def records(data):
    return [{"Type":"blob","Path":k,"Size":len(v),"Sha256":hashlib.sha256(v).hexdigest()} for k,v in data.items()]

class ShardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output=Path(self.tmp.name)/"out"
    def run_cli(self,data=DATA, **args):
        def serve(url,timeout):
            path=parse_qs(urlparse(url).query)["FilePath"][0]
            return io.BytesIO(data[path])
        with patch.object(s,"read_manifest",return_value=records(data)),patch.object(s,"urlopen",side_effect=serve):
            defaults={"repo":"org/model","revision":"pin123","output":self.output,"limit":100000}
            return s.run(**(defaults|args))
    def test_stage(self):
        self.assertTrue(self.run_cli()["verified"])
        self.assertEqual(json.loads((self.output/".shardloom-receipt.json").read_text())["revision"],"pin123")
        self.assertEqual((self.output/"model.safetensors").read_bytes(),DATA["model.safetensors"])
    def test_budget(self):
        with self.assertRaisesRegex(ValueError,"limit"):
            self.run_cli(limit=1)
        self.assertFalse(self.output.exists())
    def test_metadata(self):
        self.run_cli(metadata_only=True)
        self.assertFalse((self.output/"model.safetensors").exists())
    def test_plan(self):
        self.assertEqual(len(self.run_cli(plan=True)["files"]),4)
        self.assertFalse(self.output.exists())
    def test_integrity(self):
        with self.assertRaisesRegex(ValueError,"verification"):
            s.copy_verified(io.BytesIO(b"no"),io.BytesIO(),{"size":2,"sha256":"0"*64})
    def test_short_read(self):
        with self.assertRaisesRegex(ValueError,"truncated"):
            s.copy_verified(io.BytesIO(b"x"),io.BytesIO(),{"size":2,"sha256":"0"*64})
    def test_missing_shard(self):
        with self.assertRaisesRegex(ValueError,"missing shards"):
            self.run_cli(DATA|{"model.safetensors.index.json":b'{"weight_map":{"tensor":"other.safetensors"}}'})
        self.assertFalse(self.output.exists())
    def test_no_clobber(self):
        self.output.mkdir()
        (self.output/"keep").write_text("existing")
        with self.assertRaisesRegex(ValueError,"already exists"): self.run_cli()
        self.assertEqual((self.output/"keep").read_text(),"existing")
    def test_only_data(self):
        r=self.run_cli(DATA|{"../escape.json":b"x","model.py":b"x","pickle.bin":b"x"})
        self.assertEqual(set(r["files"]),set(DATA))
    def test_bad_repo(self):
        with self.assertRaisesRegex(ValueError,"owner/model"):
            s.endpoint("example.com/path/../foo","/repo")
    def test_license(self):
        d=DATA.copy()
        d.pop("LICENSE")
        with self.assertRaisesRegex(ValueError,"LICENSE"): self.run_cli(d)
    def test_case_collision(self):
        with self.assertRaisesRegex(ValueError,"ambiguous"):
            self.run_cli(DATA|{"MODEL.safetensors":b"x"})
