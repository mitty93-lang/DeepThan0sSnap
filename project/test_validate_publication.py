from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
import zipfile

from validate_publication import check_archive


class Archive(unittest.TestCase):
    def test_exact_archive(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"candidate.zip"
            data=b"location and quantity are inert data"
            with zipfile.ZipFile(p,"w") as f:
                f.writestr("notes.txt",data)
                f.writestr("SHA256SUMS",sha256(data).hexdigest()+"  notes.txt\n")
            check_archive(p)

    def test_wrong_internal_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"candidate.zip"
            with zipfile.ZipFile(p,"w") as f:
                f.writestr("notes.txt","changed data")
                f.writestr("SHA256SUMS",sha256(b"prior approved data").hexdigest()+"  notes.txt\n")
            with self.assertRaisesRegex(ValueError,"embedded digest differs"):
                check_archive(p)

    def test_extra_unlisted_member(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"candidate.zip"
            with zipfile.ZipFile(p,"w") as f:
                f.writestr("notes.txt","test")
                f.writestr("extra.txt","unlisted")
                f.writestr("SHA256SUMS",sha256(b"test").hexdigest()+"  notes.txt\n")
            with self.assertRaisesRegex(ValueError,"unmanifested"):
                check_archive(p)

    def test_traversal_path_rejected_without_extraction(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"candidate.zip"
            with zipfile.ZipFile(p,"w") as f:
                f.writestr("../outside.txt","not extracted")
                f.writestr("SHA256SUMS",sha256(b"not extracted").hexdigest()+"  ../outside.txt\n")
            with self.assertRaisesRegex(ValueError,"unsafe or duplicate"):
                check_archive(p)
            self.assertFalse((Path(td).parent/"outside.txt").exists())

class NestedManifest(unittest.TestCase):
    def test_root_must_cover_nested_data(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"nested.zip"
            nested=(sha256(b"ok").hexdigest()+"  item\n").encode()
            for payload in (b"ok",b"changed"):
                with zipfile.ZipFile(p,"w") as z:
                    z.writestr("upstream/item",payload)
                    z.writestr("upstream/SHA256SUMS",nested)
                    z.writestr("SHA256SUMS",sha256(nested).hexdigest()+"  upstream/SHA256SUMS\n"+sha256(b"ok").hexdigest()+"  upstream/item\n")
                if payload==b"ok":
                    check_archive(p)
                else:
                    with self.assertRaises(ValueError):
                        check_archive(p)
