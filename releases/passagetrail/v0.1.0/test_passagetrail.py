from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import unittest
from copy import deepcopy
from passagetrail import collect,terms,strict
RAW=Path("packet.json").read_bytes()
P=json.loads(RAW)
Q=json.loads(Path("example.json").read_text())
class Trail(unittest.TestCase):
    def test_independent_packet_result(self):
        r=collect(P,Q)
        self.assertEqual([x["source"] for x in r["seed_passages"]],["guide","notice"])
        [x]=r["linked_passages"]
        self.assertEqual((x["source"],x["paragraph"],x["revision"],x["via"]),("desk",1,"desk-r4",["guide","notice"]))
        self.assertEqual(x["paragraph_sha256"],sha256(b"The retrieval deadline is 16:00 for oversize maps.").hexdigest())
    def test_never_two_hops(self):
        self.assertEqual(collect(P,dict(Q,follow="annex"))["linked_passages"],[])
    def test_dangling_link_rejected(self):
        d=deepcopy(P);d["sources"][0]["local_refs"]=["missing"]
        with self.assertRaises(ValueError): collect(d,Q)
    def test_zero_linked(self):
        r=collect(P,dict(Q,follow="unavailable"))
        self.assertEqual((r["status"],len(r["linked_passages"])),("incomplete",0))
    def test_unicode_search_does_not_modify_text(self):
        self.assertEqual(terms("Ａrchive"),{"archive"})
    def test_duplicate_key(self):
        with self.assertRaises(ValueError): json.loads('{"a":0,"a":1}',object_pairs_hook=strict)
    def test_cli(self):
        b=[sys.executable,"-B","passagetrail.py","packet.json","example.json","--packet-sha256"]
        self.assertEqual(subprocess.run(b+[sha256(RAW).hexdigest()],capture_output=True).returncode,0)
        self.assertEqual(subprocess.run(b+["0"*64],capture_output=True).returncode,2)
