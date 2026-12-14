import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from contractdiff import compare

S={"type":"string"}
def E(*values): return S | {"enum":list(values)}
def A(items=S,**kw): return {"type":"array","items":items,**kw}
def O(props,req=()): return {"type":"object","properties":props,"required":list(req),"additionalProperties":False}

class Tests(unittest.TestCase):
    def test_enum_reference(self):
        enums=[E(*v) for n in range(1,4) for v in itertools.combinations(("a","b","c"),n)]
        for p,q in itertools.product(enums,repeat=2):
            ref=all(x in q["enum"] for x in p["enum"])
            self.assertEqual(compare(p,q)["accepts_all_old_arguments"],ref)
    def test_arrays_finite_reference(self):
        def language(vals,m,n):
            return {s for i in range(m,n+1) for s in itertools.product(vals,repeat=i)}
        lang=[(A(E(*v),minItems=m,maxItems=n),language(v,m,n)) for v in [("a",),("a","b"),("b",)] for m in range(3) for n in range(m,3)]
        for (x,a),(y,b) in itertools.product(lang,repeat=2):
            self.assertEqual(compare(x,y)["accepts_all_old_arguments"],a<=b)
    def test_nested_closed(self):
        a=O({"a/b~c":A(O({"label":E("a","b")}))})
        b=O({"a/b~c":A(O({"label":E("a")},["label"]))})
        findings=compare(a,b)["old_to_new_findings"]
        self.assertEqual([i["reason"] for i in findings],["new_required_property","allowed_strings_narrowed"])
        self.assertEqual(findings[0]["schema_path"],"/a~1b~0c/[]/label")
        self.assertEqual(findings[0]["location"],["a/b~c",None,"label"])
    def test_direction_optional_and_numbers(self):
        a=O({"n":{"type":"integer"}})
        b=O({"n":{"type":"number"},"note":S})
        r=compare(a,b)
        self.assertTrue(r["accepts_all_old_arguments"])
        self.assertFalse(r["accepts_all_new_arguments"])
    def test_unsupported(self):
        for bad in (True, {"type":["object","null"]}, O({})|{"patternProperties":{}}, A(maxItems=-1), O({"x":S},["x","x"]), S|{"enum":[]}, S|{"$ref":"x"}):
            with self.assertRaises(ValueError): compare(bad,S)
    def test_cli(self):
        p=Path(__file__).parent
        r=subprocess.run([sys.executable,str(p/"contractdiff.py"),str(p/"old.json"),str(p/"new.json")],capture_output=True)
        self.assertEqual(r.returncode,1)
        self.assertEqual(json.loads(r.stdout),json.loads((p/"EXPECTED.json").read_text()))

if __name__=="__main__":
    unittest.main()
