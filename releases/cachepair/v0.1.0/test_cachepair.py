import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from cachepair import compare,parse

D=Path(__file__).parent


def make(**patch):
    d={"id":"r","route":"r1","model":"m","revision":"z","status":"complete",
       "usage":{"prompt_tokens":20,"prompt_cache_hit_tokens":15,"prompt_cache_miss_tokens":5}}
    return d|patch


def encode(*rows):
    return ("\n".join(json.dumps(x) for x in rows)+"\n").encode()


class Tests(unittest.TestCase):
    def test_independent_weighted_reference(self):
        b=(D/"before.jsonl").read_bytes()
        a=(D/"after.jsonl").read_bytes()
        g=compare(b,a)["groups"][0]
        self.assertEqual(g["paired_prompt_tokens"],100+900)
        self.assertEqual((g["before_hit_rate"],g["after_hit_rate"],g["hit_rate_change"]),("9/20","7/10","1/4"))
        self.assertEqual((g["cached_token_change"],g["uncached_token_change"]),(250,-250))
        self.assertEqual(compare(b,a)["before_sha256"],hashlib.sha256(b).hexdigest())
    def test_independent_groups(self):
        u=make()
        v=make(id="other",route="r2")
        r=compare(encode(u,v),encode(v,u))
        self.assertTrue(r["all_requests_aligned"])
        self.assertEqual([g["route"] for g in r["groups"]],["r1","r2"])
        self.assertEqual([g["cached_token_change"] for g in r["groups"]],[0,0])
    def test_excludes_incomparable_pairs(self):
        variants=[(dict(revision="z2"),"route_model_or_revision_changed"),
                  (dict(status="failed"),"incomplete_request"),(dict(usage=None),"missing_cache_counters"),
                  (dict(usage={"prompt_tokens":20,"prompt_cache_hit_tokens":15,"prompt_cache_miss_tokens":4}),"counters_do_not_add_up"),
                  (dict(usage={"prompt_tokens":21,"prompt_cache_hit_tokens":15,"prompt_cache_miss_tokens":6}),"prompt_token_count_changed")]
        for change,expected in variants:
            r=compare(encode(make()),encode(make(**change)))
            self.assertEqual(r["exclusions"],[{"id":"r","reason":expected}])
            self.assertFalse(r["groups"])
    def test_unmatched_and_zero(self):
        z=make(usage=dict.fromkeys(("prompt_tokens","prompt_cache_hit_tokens","prompt_cache_miss_tokens"),0))
        r=compare(encode(z,make(id="before")),encode(z,make(id="after")))
        self.assertEqual(r["groups"][0]["after_hit_rate"],None)
        self.assertEqual([x["reason"] for x in r["exclusions"]],["missing_before","missing_after"])
    def test_faults(self):
        for raw in [b"",b"{}\n",encode(make(),make()),encode(make(usage=dict.fromkeys(("prompt_tokens","prompt_cache_hit_tokens","prompt_cache_miss_tokens"),False)))]:
            with self.assertRaises(ValueError): parse(raw)
    def test_exact_real_cli(self):
        got=subprocess.check_output([sys.executable,str(D/"cachepair.py"),str(D/"before.jsonl"),str(D/"after.jsonl")])
        self.assertEqual(got,(D/"EXPECTED.json").read_bytes())

if __name__=="__main__":
    unittest.main()
