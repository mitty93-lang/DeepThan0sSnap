import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from version_route import audit,catalogue

R=Path("routes.json").read_bytes()
Q=Path("requests.json").read_bytes()


def enc(x):return json.dumps(x).encode()


def plan(**patch):
    q=json.loads(Q)[0];q.update(patch)
    return audit(R,enc([q]))["results"][0]


class Tests(unittest.TestCase):
    def test_expected_sample(self):
        self.assertEqual(audit(R,Q),json.loads(Path("example-result.json").read_text()))

    def test_pin_resolution(self):
        x=plan()
        self.assertEqual((x["status"],x["snapshot"]),("ready","fast-202612"))

    def test_boundaries(self):
        for at,want in (("2026-11-30T18:00:00-06:00","fast-202612"),("2026-11-30T23:59:59Z","fast-202610")):
            x=plan(at=at,protocol="chat",features=[])
            self.assertEqual(x["snapshot"],want)

    def test_exclusive_expiry(self):
        self.assertEqual(plan(at="2027-01-01T00:00:00Z")["status"],"not_documented")

    def test_retired_and_opt_in(self):
        self.assertEqual(plan(model="legacy-chat")["status"],"retired")
        self.assertTrue(plan(model="legacy-chat",allow_replacement=True)["uses_approved_replacement"])

    def test_no_cross_scope_or_provider(self):
        for fields in ({"scope":"managed-api"},{"provider":"different"}):
            self.assertEqual(plan(**fields)["status"],"not_documented")

    def test_incompatible_features(self):
        d=plan(features=["audio"],protocol="anthropic")
        self.assertEqual(d["status"],"incompatible")
        self.assertFalse(d["protocol_supported"])
        self.assertEqual(d["missing_features"],["audio"])

    def test_overlap(self):
        routes=json.loads(R)
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            catalogue(enc([*routes,copy.deepcopy(routes[0])]))

    def test_cycle(self):
        d=json.loads(R); row=copy.deepcopy(d[-1]); row.update(model="model-fast",target="preferred")
        d=[x for x in d if x["model"]!="model-fast"]+[row]
        self.assertEqual(audit(enc(d),Q)["results"][0]["status"],"alias_cycle")

    def test_source_rejects_credentials(self):
        d=json.loads(R);d[0]["source"]="https://a:secret@example.org/"
        with self.assertRaisesRegex(ValueError,"public HTTPS"):catalogue(enc(d))

    def test_duplicate_ids_and_raw_json(self):
        q=json.loads(Q)
        with self.assertRaisesRegex(ValueError,"Duplicate request"):
            audit(R,enc(q+[q[0]]))
        with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
            audit(b'{"x":3,"x":4}',Q)

    def test_start_in_future(self):
        self.assertEqual(plan(at="2026-01-01T00:00:00Z")["status"],"not_documented")

    def test_cli(self):
        out=subprocess.run([sys.executable,"version_route.py","routes.json","requests.json"],capture_output=True)
        self.assertEqual(out.returncode,1)
        self.assertEqual(json.loads(out.stdout),json.loads(Path("example-result.json").read_text()))
