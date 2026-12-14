"""Release qualification: parsers/IO and actual local visual grounding."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import chromalens as c

HERE=Path(__file__).resolve().parent
F=json.loads((HERE/"fixture-images.json").read_bytes())

def args():
    keys=["CHROMALENS_RUNTIME","CHROMALENS_MODEL","CHROMALENS_PROJECTOR"]
    paths=[os.environ.get(k) for k in keys]
    if not all(paths):
        raise RuntimeError("Set the three documented CHROMALENS runtime paths; live tests are required")
    return [item for k,path in zip(keys,paths) for item in ("--"+k.split("_")[-1].lower(),path)]

def fixtures(directory):
    for key,val in F.items():
        (directory/key).write_bytes(base64.b64decode(val))

class Vision(unittest.TestCase):
    def test_png_dimensions(self):
        self.assertEqual(c.dimensions(base64.b64decode(F["red.png"])),("image/png",192,160))

    def test_jpeg_dimensions(self):
        self.assertEqual(c.dimensions(base64.b64decode(F["blue.jpeg"])),("image/jpeg",192,160))

    def test_reject_corrupt_png_crc_and_jpeg(self):
        bad=bytearray(base64.b64decode(F["red.png"]));bad[20]^=1
        for b in (bad,b"\xff\xd8x\xff\xd9",b"<svg>"):
            with self.subTest(b=bytes(b)[:12]),self.assertRaises(c.InputError):
                c.dimensions(b)

    def test_reject_external_paths_and_url(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for name in ("../a.png","https://example.com/a.png","/x.jpg","C:/a","none"):
                with self.subTest(name=name),self.assertRaises(c.InputError):
                    c.image(name,p)
            if os.name!="nt":
                (p/"a.png").symlink_to(HERE/"jobs.jsonl")
                with self.assertRaises(c.InputError):
                    c.image("a.png",p)

    def test_image_size(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/"big.png").write_bytes(b" "* (c.MAX_IMAGE+1))
            with self.assertRaisesRegex(c.InputError,"4 MiB"):
                c.image("big.png",p)

    def test_job_input(self):
        self.assertEqual(len(c.read_jobs(HERE/"jobs.jsonl")),3)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"a")
            for x in ('{"id":"a","id":"b","image":"not","question":"test"}',
                      '{"id":"a","image":"not","question":"<__media__>"}',
                      '{"id":"a","image":"not","question":"test"}\n{"id":"a","image":"not","question":"test"}'):
                p.write_text(x)
                with self.assertRaises(c.InputError):
                    c.read_jobs(p)

    def test_bad_runtime_hash(self):
        with self.assertRaisesRegex(c.InputError,"SHA-256"):
            c.verify(HERE/"jobs.jsonl","runtime")

    def test_live_png_jpeg_and_recover_from_invalid_middle_job(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);fixtures(root)
            source=(HERE/"jobs.jsonl").read_text().splitlines()
            q=json.loads(source[0]);q.update(id="missing",image="missing.png")
            source.insert(1,json.dumps(q))
            jobs=root/"jobs.jsonl";jobs.write_text("\n".join(source)+"\n")
            p=subprocess.run([sys.executable,str(HERE/"chromalens.py"),str(jobs),"--root",str(root),
                             "--max-tokens","16",*args()],capture_output=True,text=True,timeout=100)
            rows=[json.loads(x) for x in p.stdout.splitlines()]
            self.assertEqual(p.returncode,1,p.stderr)
            self.assertEqual([r["id"] for r in rows],["red","missing","blue","green"])
            self.assertEqual(rows[1]["status"],"error")
            original=[json.loads(x) for x in (HERE/"example-results.jsonl").read_text().splitlines()]
            for i,exp in zip((0,2,3),original):
                self.assertEqual(rows[i]["image_sha256"],exp["image_sha256"])
                self.assertEqual(rows[i]["status"],"complete")
                self.assertRegex(rows[i]["answer"].lower(),r"\b"+rows[i]["id"]+r"\b")
            self.assertIn(c.ATTR,p.stderr)

    def test_live_token_limit_is_explicit(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);fixtures(root)
            j=root/"job"; j.write_text((HERE/"jobs.jsonl").read_text().splitlines()[0]+"\n")
            p=subprocess.run([sys.executable,str(HERE/"chromalens.py"),str(j),"--root",str(root),
                             "--max-tokens","1",*args()],capture_output=True,text=True,timeout=65)
            self.assertEqual(p.returncode,1,p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"],"truncated")
