import json
from pathlib import Path
import subprocess
import sys
import unittest
from quotecarry import carry
from quotetrace import digest,verify
P=Path(__file__).parent
def b(n):return(P/n).read_bytes()
def enc(x):return json.dumps(x,ensure_ascii=False).encode()
class Tests(unittest.TestCase):
    def setUp(self):
        self.old=b("previous.json");self.m=b("manifest.json");self.new=b("candidate.json");self.p=json.loads(b("policy.json"))
    def run_check(self):return carry(self.old,self.m,self.new,enc(self.p))
    def alter(self,k,value):
        d=json.loads(self.new);d["sources"][0][k]=value
        self.new=enc(d);self.p["candidate_packet_sha256"]=digest(self.new)
    def test_unique_utf8_byte_match(self):
        r=self.run_check();self.assertTrue(r["all_matches_unique"])
        s=r["quotes"][0];self.assertEqual(s["proposed_span"],[18,31])
        self.assertTrue(verify(self.new,r["proposed_manifest"])["valid"])
        self.assertNotIn("café",json.dumps(r,ensure_ascii=False))
    def test_duplicate_position_no_lock(self):
        self.alter("excerpt","café ledger. and café ledger.")
        r=self.run_check();self.assertIsNone(r["proposed_manifest"])
        self.assertEqual(r["quotes"][0]["hold"],"multiple_exact_matches")
    def test_unmatched_quote_no_silent_rewording(self):
        self.alter("excerpt","cafe ledger.")
        self.assertEqual(self.run_check()["quotes"][0]["hold"],"no_exact_match")
    def test_changed_stage_held(self):
        self.alter("stage","search")
        self.assertEqual(self.run_check()["quotes"][0]["hold"],"retrieval_stage_changed")
    def test_bad_old_lock(self):
        self.old+=b" "
        with self.assertRaisesRegex(ValueError,"lock did not verify"):self.run_check()
    def test_candidate_pin_and_mapping(self):
        self.new+=b" "
        with self.assertRaisesRegex(ValueError,"digest does not match"):self.run_check()
        self.p["candidate_packet_sha256"]=digest(self.new);self.p["revision_map"]["ledger"]=100007
        with self.assertRaisesRegex(ValueError,"mapped revision is missing"):self.run_check()
    def test_actual_cli(self):
        r=subprocess.run([sys.executable,"-B","quotecarry.py","previous.json","manifest.json","candidate.json","policy.json"],cwd=P,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(json.loads(r.stdout)["all_matches_unique"])
