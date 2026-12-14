"""ShapeGate: validate model output against a local JSON Schema contract."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, FormatChecker, SchemaError
from referencing import Registry
from referencing.exceptions import Unresolvable

MAX_FILE = 10 * 1024 * 1024
MAX_SCHEMA = 256 * 1024
MAX_RECORD = 256 * 1024
MAX_ROWS = 10000
MAX_ISSUES = 20
DRAFT = "https://json-schema.org/draft/2020-12/schema"
ASSERT_FORMATS = ("date", "ipv4", "ipv6", "uuid")
SINGLE = {"additionalProperties", "contains", "else", "if", "items", "not", "propertyNames",
          "then", "unevaluatedItems", "unevaluatedProperties", "contentSchema"}
MAP = {"$defs", "properties", "patternProperties", "dependentSchemas", "definitions"}
ARRAY = {"allOf", "anyOf", "oneOf", "prefixItems"}


class Invalid(ValueError):
    pass


def finite(number):
    value = float(number)
    if not math.isfinite(value):
        raise Invalid("non_finite_number")
    return value


def reject_constant(_):
    raise Invalid("non_finite_number")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("duplicate_key")
        result[key] = value
    return result


def read_json(data, cap):
    if len(data) > cap:
        raise Invalid("size_limit")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_float=finite, parse_constant=reject_constant)
    except Invalid:
        raise
    except UnicodeError as e:
        raise Invalid("invalid_utf8") from e
    except json.JSONDecodeError as e:
        raise Invalid("invalid_json") from e
    except (RecursionError, ValueError) as e:
        raise Invalid("structure_limit") from e


def read_file(path, cap):
    with Path(path).open("rb") as f:
        data = f.read(cap + 1)
    if len(data) > cap:
        raise Invalid("size_limit")
    return data


def check_nested(schema, root=True):
    if isinstance(schema, bool):
        return
    if not isinstance(schema, dict):
        raise Invalid("schema_invalid")
    if set(schema) & {"$id", "$dynamicRef", "$dynamicAnchor", "$anchor", "$recursiveRef", "$recursiveAnchor"}:
        raise Invalid("schema_unsupported_identifier")
    if "$schema" in schema and (not root or schema["$schema"] != DRAFT):
        raise Invalid("schema_unsupported_draft")
    ref = schema.get("$ref")
    if "$ref" in schema and (not isinstance(ref, str) or not ref.startswith("#/$defs/")):
        raise Invalid("schema_reference_must_point_to_defs")
    for key in SINGLE & schema.keys():
        check_nested(schema[key], False)
    for key in ARRAY & schema.keys():
        if not isinstance(schema[key], list):
            raise Invalid("schema_invalid")
        for child in schema[key]:
            check_nested(child, False)
    for key in MAP & schema.keys():
        if not isinstance(schema[key], dict):
            raise Invalid("schema_invalid")
        for child in schema[key].values():
            check_nested(child, False)


def contract(raw):
    schema = read_json(raw, MAX_SCHEMA)
    try:
        check_nested(schema)
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema, registry=Registry(), format_checker=FormatChecker(formats=ASSERT_FORMATS))
    except (SchemaError, RecursionError) as e:
        raise Invalid("schema_invalid") from e


def pointer(path):
    return "".join("/" + str(item).replace("~", "~0").replace("/", "~1") for item in path)


def record_result(raw, validator, line):
    row = {"line":line, "sha256":hashlib.sha256(raw).hexdigest(), "valid":False}
    try:
        value = read_json(raw, MAX_RECORD)
        issues = []
        for i, issue in enumerate(validator.iter_errors(value)):
            if i == MAX_ISSUES:
                row["truncated"] = True
                break
            issues.append({"code":"schema_violation","keyword":issue.validator,
                           "path":pointer(issue.absolute_path),"schema_path":pointer(issue.absolute_schema_path)})
        if issues:
            row["issues"] = issues
        else:
            row["valid"] = True
    except Invalid as e:
        row["issues"] = [{"code":str(e)}]
    except (RecursionError, Unresolvable) as e:
        raise Invalid("schema_reference_invalid_or_recursive") from e
    return row


def check(raw, validator, jsonl):
    if len(raw) > MAX_FILE:
        raise Invalid("size_limit")
    if not jsonl:
        return [record_result(raw, validator, 1)]
    rows = raw.split(b"\n", MAX_ROWS)
    if rows and rows[-1] == b"":
        rows.pop()
    if not rows or len(rows) > MAX_ROWS:
        raise Invalid("row_limit")
    return [record_result(row, validator, index) for index,row in enumerate(rows, 1)]


def report(data):
    print(json.dumps(data, ensure_ascii=True, sort_keys=True, separators=(",", ":")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", required=True, help="Trusted local Draft 2020-12 schema")
    parser.add_argument("--jsonl", action="store_true")
    parser.add_argument("input", help="JSON path, JSONL path, or - for stdin")
    arg = parser.parse_args()
    try:
        schema_raw = read_file(arg.schema, MAX_SCHEMA)
        validator = contract(schema_raw)
        cap = MAX_FILE if arg.jsonl else MAX_RECORD
        raw = sys.stdin.buffer.read(cap+1) if arg.input == "-" else read_file(arg.input, cap)
        if len(raw) > cap:
            raise Invalid("size_limit")
        records = check(raw, validator, arg.jsonl)
    except (Invalid, OSError) as e:
        report({"status":"error","code":"file_error" if isinstance(e,OSError) else str(e)})
        return 2
    good = sum(row["valid"] for row in records)
    report({"status":"valid" if good == len(records) else "invalid", "schema_sha256":hashlib.sha256(schema_raw).hexdigest(),
            "records":records, "valid_count":good, "invalid_count":len(records)-good})
    return int(good != len(records))


if __name__ == "__main__":
    sys.exit(main())
