import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent

class RegionClaspChecks(unittest.TestCase):
    def setUp(self):
        obj=tempfile.TemporaryDirectory()
        self.addCleanup(obj.cleanup)
        self.work=Path(obj.name)
        for name in ("deployment","policy","terms"):
            (self.work/(name+".json")).write_bytes((ROOT/(name+".json")).read_bytes())
    def modify(self,name,**kv):
        p=self.work/(name+".json")
        d=json.loads(p.read_text());d.update(kv);p.write_text(json.dumps(d))
    def approve_fixture(self):
        self.modify("policy",approved_terms_sha256=hashlib.sha256((self.work/"terms.json").read_bytes()).hexdigest())
    def run_cli(self,when="2026-12-13"):
        return subprocess.run([sys.executable,str(ROOT/"region_clasp.py"),
            *[str(self.work/(key+".json")) for key in ("deployment","terms","policy")],
            "--as-of",when],text=True,capture_output=True,timeout=10)
    def reasons(self,*codes,when="2026-12-13"):
        out=self.run_cli(when)
        self.assertEqual(out.returncode,1,out.stderr)
        self.assertFalse(json.loads(out.stdout)["allowed"])
        self.assertEqual(set(json.loads(out.stdout)["reasons"]),set(codes))
    def test_approved_endpoint(self):
        out=self.run_cli()
        self.assertEqual(out.returncode,0,out.stderr)
        report=json.loads(out.stdout)
        self.assertTrue(report["allowed"])
        self.assertIn("Adam Joseph Rivers",out.stderr)
        self.assertNotIn("example.invalid",out.stdout)
        self.assertNotIn("TEST-CONTRACT",out.stdout)
    def test_no_transferring_provider_claims(self):
        self.modify("deployment",provider="another-provider")
        self.reasons("route_mismatch:provider")
    def test_exact_full_endpoint(self):
        self.modify("deployment",endpoint="https://tenant.example.invalid/models/other")
        self.reasons("route_mismatch:endpoint")
    def test_rerouted_region(self):
        self.modify("deployment",selected_region="eu-example-2")
        self.reasons("route_mismatch:selected_region")
    def test_terms_bytes_changed(self):
        p=self.work/"terms.json";p.write_bytes(p.read_bytes()+b"\n")
        self.reasons("terms_digest_not_approved")
    def test_hosting_and_processing_are_independent(self):
        self.modify("terms",hosting_region="eu-example-2",processing_regions=["eu-example-1","us-example-1"])
        self.approve_fixture()
        self.reasons("hosting_region_not_allowed","processing_region_not_allowed")
    def test_retention_training_lifecycle(self):
        self.modify("terms",retention_days=8,training_use=True,lifecycle="preview")
        self.approve_fixture()
        self.reasons("retention_too_long","training_use_not_allowed","lifecycle_not_allowed")
    def test_expiration_boundary(self):
        self.assertEqual(self.run_cli("2026-12-31").returncode,0)
        self.reasons("terms_not_in_effect","review_too_old",when="2027-01-01")
    def test_stale_review_and_future(self):
        self.modify("policy",max_review_age_days=3)
        self.reasons("review_too_old")
        self.reasons("terms_not_in_effect",when="2026-11-29")
    def test_rejects_global_or_unknown_scope(self):
        for scope in ("global","unknown"):
            self.modify("terms",processing_regions=[scope])
            self.assertEqual(self.run_cli().returncode,2)
    def test_credentials_not_echoed(self):
        self.modify("deployment",endpoint="https://badsecret@tenant.example.invalid")
        result=self.run_cli()
        self.assertEqual(result.returncode,2)
        self.assertNotIn("badsecret",result.stdout+result.stderr)
    def test_rejects_unknown_fields(self):
        self.modify("terms",extra=False)
        self.assertEqual(self.run_cli().returncode,2)
    def test_duplicate_json_keys_fail(self):
        (self.work/"policy.json").write_text('{"key":0,"key":1}')
        self.assertEqual(self.run_cli().returncode,2)

if __name__=="__main__":
    unittest.main()
