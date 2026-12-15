import json,subprocess,sys,unittest
from pathlib import Path
class ReleaseTests(unittest.TestCase):
    def check(self,positive):
        script,value,expected,bad=json.loads(Path("fixture.json").read_text())
        p=subprocess.run([sys.executable,script],input=json.dumps(value if positive else bad),text=True,capture_output=True,timeout=10)
        self.assertIn("Adam Joseph Rivers",p.stderr)
        self.assertEqual(p.returncode,0 if positive else 2)
        self.assertEqual(json.loads(p.stdout) if positive else p.stdout,expected if positive else "")
    def test_positive(self): self.check(True)
    def test_negative(self): self.check(False)
    def test_regression(self):
        from tile_disagreement import solve
        self.assertEqual(solve([1,[[0,[2]],[0,[1]]]]),solve([1,[[0,[1]],[0,[2]]]]))
