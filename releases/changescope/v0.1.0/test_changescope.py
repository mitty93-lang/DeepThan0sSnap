import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from changescope import plan
from example_setup import fixture
P=Path(__file__).parent
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.base=Path(t.name)/"demo"
        self.args=fixture(self.base)
    def test_expected_closure(self):
        r=plan(*self.args);self.assertTrue(r["review_ready"])
        self.assertEqual(r["changed_modules"],["note","readings","retired"])
        impact={x["module"]:x for x in r["impact"]}
        self.assertEqual(impact["consumer"]["drivers"],["readings"]);self.assertEqual(impact["note"]["drivers"],["note","retired"])
        self.assertIn("test.old-path",r["tests"])
    def test_review_unmapped_present_module(self):
        raw,a,b=self.args;p=json.loads(raw);del p["review_tests"]["consumer"]
        r=plan(json.dumps(p).encode(),a,b);self.assertFalse(r["review_ready"]);self.assertEqual(r["unmapped_present_modules"],["consumer"])
    def test_cycle_regression_holds(self):
        raw,a,b=self.args;(b/"readings.py").write_text("import consumer\n")
        r=plan(raw,a,b)
        self.assertEqual(r["new_static_cycles"],[("consumer","dashboard","readings")]);self.assertFalse(r["review_ready"])
    def test_unchanged_sources_have_empty_scope(self):
        raw,a,_=self.args;p=json.loads(raw);p["after"]=p["before"]
        r=plan(json.dumps(p).encode(),a,a)
        self.assertTrue(r["review_ready"]);self.assertEqual(r["impact"],[])
    def test_does_not_execute_source(self):
        raw,a,b=self.args;(b/"readings.py").write_text("raise RuntimeError('must not run')\n")
        self.assertIn("readings",plan(raw,a,b)["changed_modules"])
    def test_invalid_manifest(self):
        raw,a,b=self.args;p=json.loads(raw);p["after"]["modules"]["ghost"]=False
        with self.assertRaises(ValueError):plan(json.dumps(p).encode(),a,b)
        with self.assertRaises(ValueError):plan(b'{"before":1,"before":2}',a,b)
    def test_actual_cli(self):
        p=subprocess.run([sys.executable,"-B",str(P/"changescope.py"),"plan.json","before","after"],cwd=self.base,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(len(json.loads(p.stdout)["tests"]),5)
