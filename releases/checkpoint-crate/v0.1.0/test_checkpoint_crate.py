import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
import checkpoint_crate as c

FILES=os.getenv("CHECKPOINTCRATE_ASSETS")


class Tests(unittest.TestCase):
    def test_manifest_matches_publish(self):
        self.assertEqual(json.loads(c.doc()),json.loads(Path("pinned-files.json").read_text()))
        self.assertEqual(set(c.ATTRS["files"]),set(c.PINS))

    def test_wrong_bytes(self):
        with self.assertRaisesRegex(ValueError,"hash mismatch"):
            c.check_item("tok512.bin",b"a"*6227)

    def test_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError,"regular distribution file"):
            c.file_set(tmp)

    def test_missing_zip_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"archive.zip"
            with ZipFile(p,"w") as z:z.writestr(c.META,c.doc())
            with self.assertRaisesRegex(ValueError,"missing"):c.archive(p)

    def test_unsafe_path_never_extracted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"archive.zip"
            with ZipFile(p,"w") as z:
                for key in c.PINS:z.writestr(key,b"")
                z.writestr("../escape",c.doc())
            target=Path(tmp)/"install"
            with self.assertRaises(ValueError):c.install(p,target)
            self.assertFalse(target.exists())

    def test_cli_manifest(self):
        r=subprocess.check_output([sys.executable,"checkpoint_crate.py","manifest"])
        self.assertEqual(r,c.doc())

    @unittest.skipUnless(FILES,"requires the pinned upstream data")
    def test_archives_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=(Path(tmp)/x for x in ("a.zip","b.zip"))
            c.build(FILES,a);c.build(FILES,b)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertEqual(hashlib.sha256(a.read_bytes()).hexdigest(),"6e032db52ef29663dd8f7124954de9b9aa34725ca3b923d47a5800f8c5bb76f7")

    @unittest.skipUnless(FILES,"requires the pinned upstream data")
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.zip"; a.write_bytes(b"keep")
            with self.assertRaises(FileExistsError):c.build(FILES,a)
            self.assertEqual(a.read_bytes(),b"keep")

    @unittest.skipUnless(FILES,"requires the pinned upstream data")
    def test_installs_all_verified_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.zip"; p=Path(tmp)/"check"
            c.build(FILES,a);c.install(a,p)
            self.assertEqual(c.file_set(FILES),c.file_set(p))
            with self.assertRaises(FileExistsError):c.install(a,p)

    @unittest.skipUnless(FILES,"requires the pinned upstream data")
    def test_tampered_zip_payload_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.zip"; data=c.file_set(FILES); data["tok512.bin"]=bytes(len(data["tok512.bin"]))
            with ZipFile(a,"w") as z:
                for p,b in data.items():z.writestr(p,b)
                z.writestr(c.META,c.doc())
            with self.assertRaisesRegex(ValueError,"hash mismatch"):c.archive(a)

    @unittest.skipUnless(FILES and shutil.which("cc"),"requires pinned inputs and C compiler")
    def test_clean_installed_cpu_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.zip";p=Path(tmp)/"check"
            c.build(FILES,a);c.install(a,p)
            subprocess.run(["cc","-O2","-std=c11","-D_GNU_SOURCE","run.c","-lm","-o","infer"],cwd=p,timeout=20,check=True,capture_output=True)
            r=subprocess.run(["./infer","stories260K.bin","-z","tok512.bin","-i","Once upon a time","-t","0","-n","16","-s","1"],cwd=p,timeout=10,check=True,capture_output=True,text=True)
            self.assertIn("Once upon a time, there was a little girl named Lily.",r.stdout)
