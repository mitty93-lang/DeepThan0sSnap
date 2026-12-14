import importlib.metadata,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from contractrollout import qualify
def copy(p):
    for n in ("manifest.json","old.json","new.json","fixtures.jsonl"):(p/n).write_bytes(Path(n).read_bytes())
class Tests(unittest.TestCase):
    def test_breakage(self):
        a=qualify(Path("manifest.json"))
        self.assertFalse(a["ready"]);self.assertEqual((a["counts"]["forward_regressions"],a["counts"]["accepted_new_only"]),(1,1))
        self.assertIn("schema_breaks_rollback",a["reasons"])
    def test_stable_contract_negative_controls(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);copy(p);(p/"new.json").write_bytes((p/"old.json").read_bytes())
            (p/"fixtures.jsonl").write_text('{"id":"valid","arguments":{"labels":["paper"]},"expected_old":true,"expected_new":true}\n{"id":"negative-control","arguments":{"labels":[false]},"expected_old":false,"expected_new":false}\n')
            o=qualify(p/"manifest.json");self.assertTrue(o["ready"]);self.assertEqual(o["counts"]["rejected_both"],1)
    def test_no_approved_examples_cannot_pass(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);copy(p);(p/"new.json").write_bytes((p/"old.json").read_bytes());(p/"fixtures.jsonl").write_text('{"id":"invalid-only","arguments":{"labels":[false]},"expected_old":false,"expected_new":false}\n')
            self.assertIn("missing_accepted_coverage",qualify(p/"manifest.json")["reasons"])
    def test_mislabeled_case(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);copy(p);f=p/"fixtures.jsonl";f.write_text(f.read_text().replace('"expected_old":true','"expected_old":false',1))
            self.assertEqual(qualify(p/"manifest.json")["counts"]["expectation_mismatches"],1)
    def test_forbid_external_ref(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);copy(p);(p/"new.json").write_text('{"$ref":"https://example.org/unknown"}')
            with self.assertRaises(ValueError):qualify(p/"manifest.json")
    def test_cli(self):
        p=subprocess.run([sys.executable,"contractrollout.py","manifest.json"],capture_output=True,text=True)
        self.assertEqual(p.returncode,1);self.assertNotIn('"arguments"',p.stdout)
