import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from shapegate import Invalid, MAX_RECORD, contract, check, pointer, read_json, record_result

SCHEMA = Path("contract.json").read_bytes()
GOOD = Path("example.json").read_bytes()


def cfg(value):
    return contract(json.dumps(value).encode())


class ShapeTests(unittest.TestCase):
    def run_cli(self,*args,input=None):
        p = subprocess.run([sys.executable,"shapegate.py",*args],input=input,capture_output=True,timeout=8)
        return p.returncode,json.loads(p.stdout),p.stderr

    def test_good_ref_and_digest(self):
        row = check(GOOD,contract(SCHEMA),False)[0]
        self.assertEqual(row,{"line":1,"valid":True,"sha256":hashlib.sha256(GOOD).hexdigest()})

    def test_jsonl_actual_entrypoint(self):
        code,row,err = self.run_cli("--schema","contract.json","--jsonl","example.jsonl")
        self.assertEqual((code,err),(1,b""))
        self.assertEqual((row["valid_count"],row["invalid_count"]),(1,1))
        self.assertEqual(row["records"][1]["issues"][0]["keyword"],"format")
        self.assertEqual(row["records"][1]["issues"][0]["path"],"/review_by")
        self.assertEqual(row["schema_sha256"],hashlib.sha256(SCHEMA).hexdigest())

    def test_stdin(self):
        code,row,_=self.run_cli("--schema","contract.json","-",input=GOOD)
        self.assertEqual(code,0)
        self.assertEqual(row["status"],"valid")

    def test_bad_schema_path(self):
        code,row,_=self.run_cli("--schema","nonexistent.json","example.json")
        self.assertEqual((code,row),(2,{"status":"error","code":"file_error"}))

    def test_ref_and_format(self):
        value=json.loads(GOOD)
        value.update(labels=["bad"],review_by="2026-02-29")
        row=record_result(json.dumps(value).encode(),contract(SCHEMA),1)
        self.assertEqual({x["keyword"] for x in row["issues"]},{"enum","format"})

    def test_redaction(self):
        value=json.loads(GOOD)
        value["labels"]=["DO_NOT_LOG_THIS"]
        row=record_result(json.dumps(value).encode(),contract(SCHEMA),1)
        self.assertNotIn("DO_NOT_LOG_THIS",json.dumps(row))

    def test_duplicate_or_nonfinite_inputs(self):
        for raw,code in ((b'{"x":1,"x":2}',"duplicate_key"),(b'NaN',"non_finite_number"),
                         (b'1e999',"non_finite_number"),(b'\xff',"invalid_utf8"),
                         (b'{bad}',"invalid_json")):
            with self.subTest(raw=raw):
                self.assertEqual(record_result(raw,cfg(True),1)["issues"],[{"code":code}])

    def test_refs_are_local_only(self):
        for schema in ({"$ref":"https://example.org/schema"}, {"$ref":"file:///tmp/test"},
                       {"properties":{"object":{"$ref":"https://example.org/schema"}}},
                       {"$dynamicRef":"#/local"}, {"$id":"https://example.org/schema"},
                       {"$schema":"http://json-schema.org/draft-07/schema#"}):
            with self.subTest(schema=schema),self.assertRaises(Invalid):
                cfg(schema)

    def test_unresolved_ref_is_error(self):
        with self.assertRaisesRegex(Invalid,"schema_reference_invalid_or_recursive"):
            record_result(b'1',cfg({"$ref":"#/$defs/missing"}),1)

    def test_recursive_ref_is_bounded(self):
        schema={"$defs":{"loop":{"$ref":"#/$defs/loop"}},"$ref":"#/$defs/loop"}
        with self.assertRaisesRegex(Invalid,"schema_reference_invalid_or_recursive"):
            record_result(b'1',cfg(schema),1)

    def test_schema_shape_validation(self):
        for invalid in (b'{"type":"bogus"}',b'{"properties":[1]}',b'["not a schema"]',b'{'):
            with self.subTest(invalid=invalid),self.assertRaises(Invalid):
                contract(invalid)

    def test_schema_property_may_be_named_ref(self):
        schema={"properties":{"$ref":{"type":"integer"}}}
        self.assertFalse(record_result(b'{"$ref":"string"}',cfg(schema),1)["valid"])

    def test_size_rows_and_blank(self):
        with self.assertRaisesRegex(Invalid,"size_limit"):
            read_json(b" "*(MAX_RECORD+1),MAX_RECORD)
        with self.assertRaisesRegex(Invalid,"row_limit"):
            check(b"1\n"*10001,cfg(True),True)
        data=check(b'1\n\n2\n',cfg(True),True)
        self.assertEqual([row["valid"] for row in data],[True,False,True])

    def test_issue_cap_and_path_escape(self):
        row=record_result(b'[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]',
                          cfg({"items":{"type":"string"}}),1)
        self.assertEqual(len(row["issues"]),20)
        self.assertTrue(row["truncated"])
        self.assertEqual(pointer(["a/b","~"]),"/a~1b/~0")
