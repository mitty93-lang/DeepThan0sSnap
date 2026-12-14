import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from quotetrace import parse_packet,pin,verify

D=Path(__file__).parent

class Tests(unittest.TestCase):
    def setUp(self):
        self.packet=(D/"example-packet.json").read_bytes()
        self.sel=json.loads((D/"example-selection.json").read_text())
        self.man=json.loads((D/"example-manifest.json").read_text())
    def test_independent_bytes(self):
        d=pin(self.packet,self.sel)
        self.assertEqual(d,self.man)
        self.assertEqual(d["quotes"][1]["quote_sha256"],hashlib.sha256(b"caf\xc3\xa9").hexdigest())
        self.assertEqual(d["quotes"][0]["quote_sha256"],hashlib.sha256(b"archive card").hexdigest())
        self.assertTrue(verify(self.packet,d)["valid"])
    def test_byte_tampering(self):
        r=verify(self.packet+b"\n",self.man)
        self.assertEqual(r["reason"],"packet_sha256_mismatch")
        self.assertFalse(r["packet_matches"])
    def test_utf8_boundary_and_overrun(self):
        self.sel["quotes"][1]["end_byte"]=8
        with self.assertRaisesRegex(ValueError,"range_splits_utf8"):
            pin(self.packet,self.sel)
        self.man["quotes"][1]["end_byte"]=1000
        self.assertEqual(verify(self.packet,self.man)["quotes"][1]["problems"],["range_exceeds_excerpt"])
    def test_parent_digest_and_reassigned_revision(self):
        self.man["quotes"][1].update(quote_sha256="0"*64,parent_revision=12346)
        r=verify(self.packet,self.man)
        self.assertEqual(r["quotes"][1]["problems"],["parent_revision_mismatch","quote_digest_mismatch"])
        self.assertIsNone(r["quotes"][1]["revision_url"])
        p=json.loads(self.packet)
        p["sources"][1]["from_revision"]=12346
        with self.assertRaisesRegex(ValueError,"earlier direct or search parent"):
            parse_packet(json.dumps(p).encode())
    def test_duplicate_revision_and_spoof(self):
        p=json.loads(self.packet)
        p["sources"][1]=p["sources"][0]
        with self.assertRaises(ValueError): parse_packet(json.dumps(p).encode())
        p["sources"].pop()
        p["sources"][0]["revision_url"]="https://example.invalid/?oldid=12345"
        with self.assertRaises(ValueError): parse_packet(json.dumps(p).encode())
    def test_live_cli_and_no_quote_disclosure(self):
        cmd=[sys.executable,str(D/"quotetrace.py")]
        out=subprocess.check_output([*cmd,"pin",str(D/"example-packet.json"),str(D/"example-selection.json")])
        self.assertEqual(out,(D/"example-manifest.json").read_bytes())
        out=subprocess.check_output([*cmd,"verify",str(D/"example-packet.json"),str(D/"example-manifest.json")])
        self.assertEqual(out,(D/"EXPECTED.json").read_bytes())
        self.assertNotIn(b"archive card",out)

if __name__=="__main__":
    unittest.main()
