"""PanelQuilt: review, pin, and run data-only document extensions."""
import argparse
from collections import Counter
import hashlib
import hmac
import json
from pathlib import Path
import re
import sys
import unicodedata

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MAX_MANIFEST = 32768
MAX_TEXT = 262144
KEY = re.compile(r"[a-z][a-z0-9-]{0,47}", re.ASCII)
HEX = re.compile(r"[a-f0-9]{64}", re.ASCII)
WORD = re.compile(r"[^\W_]+", re.UNICODE)
VERSION = re.compile(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", re.ASCII)
ACTIONS = {
    "count": ("Statistics", "Count document lines, words and characters."),
    "outline": ("Heading outline", "List Markdown ATX headings outside fenced code."),
    "terms": ("Term index", "List frequent words and counts.")
}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def encode(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("Duplicate JSON key.")
        out[key] = value
    return out


def decode(raw, cap):
    if len(raw) > cap:
        raise ValueError("Input exceeds its byte limit.")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def key(value):
    return isinstance(value, str) and KEY.fullmatch(value) is not None


def label(value, maximum):
    return (isinstance(value, str) and 1 <= len(value) <= maximum and value == value.strip() and
            all(not unicodedata.category(c).startswith("C") for c in value))


def schema(doc):
    if type(doc) is not dict or set(doc) != {"schema", "id", "name", "version", "actions"}:
        raise ValueError("Manifest requires schema, id, name, version and actions.")
    if (doc["schema"] != "panelquilt.plugin.v1" or not key(doc["id"]) or not label(doc["name"], 80)
            or not isinstance(doc["version"], str) or not VERSION.fullmatch(doc["version"])):
        raise ValueError("Invalid plugin identity or schema version.")
    entries = doc["actions"]
    if type(entries) is not list or not 1 <= len(entries) <= 12:
        raise ValueError("Supply 1–12 actions.")
    seen = set()
    for entry in entries:
        if type(entry) is not dict or set(entry) != {"id", "builtin", "label", "intent_words", "limit"}:
            raise ValueError("Action requires id, builtin, label, intent_words and limit.")
        a, b, l, w, n = (entry[x] for x in ("id", "builtin", "label", "intent_words", "limit"))
        if not key(a) or a in seen or not key(b) or b not in ACTIONS or not label(l, 80):
            raise ValueError("Invalid or duplicate action.")
        seen.add(a)
        if (type(w) is not list or not 1 <= len(w) <= 12 or
                not all(key(i) and i.isascii() and i.isalpha() for i in w) or len(set(w)) != len(w)):
            raise ValueError("Intent words must be 1–12 distinct lowercase ASCII words.")
        if type(n) is not int or not 1 <= n <= 100:
            raise ValueError("The result limit must be 1–100.")
    return doc


def review(raw):
    d = schema(decode(raw, MAX_MANIFEST))
    return {"review_sha256": digest(encode(d)), "plugin": d,
            "capabilities": {a["id"]: ACTIONS[a["builtin"]][1] for a in d["actions"]}}


def valid_digest(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def check_confirm(expected, supplied):
    if not valid_digest(supplied) or not hmac.compare_digest(expected, supplied):
        raise ValueError("Confirmation hash does not match the reviewed or planned data.")


def install(raw, confirmation):
    r = review(raw)
    check_confirm(r["review_sha256"], confirmation)
    return {"schema": "panelquilt.receipt.v1", "approved_sha256": r["review_sha256"], "plugin": r["plugin"]}


def receipt(raw):
    o = decode(raw, MAX_MANIFEST * 2)
    if (type(o) is not dict or set(o) != {"schema", "approved_sha256", "plugin"}
            or o["schema"] != "panelquilt.receipt.v1"):
        raise ValueError("Invalid installation receipt.")
    d = schema(o["plugin"])
    check_confirm(digest(encode(d)), o["approved_sha256"])
    return o


def plan(r, task, raw, explicit=None):
    if not label(task, 200) or len(raw) > MAX_TEXT:
        raise ValueError("Task or document exceeds its limit.")
    raw.decode("utf-8")
    tokens = {x.lower() for x in WORD.findall(task) if x.isascii()}
    actions = r["plugin"]["actions"]
    if explicit is not None:
        selected = next((a for a in actions if a["id"] == explicit), None)
        if selected is None:
            raise ValueError("Action not present in the reviewed plugin.")
    else:
        ranked = sorted(((sum(t in tokens for t in a["intent_words"]), a["id"], a)
                         for a in actions), key=lambda x: (-x[0], x[1]))
        if not ranked[0][0] or len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
            raise ValueError("No unique intent match; explicitly select an approved action ID.")
        selected = ranked[0][2]
    capsule = {"plugin_sha256": r["approved_sha256"], "document_sha256": digest(raw),
               "plugin_id": r["plugin"]["id"], "action_id": selected["id"],
               "builtin": selected["builtin"], "limit": selected["limit"], "task": task}
    return {**capsule, "approval_sha256": digest(encode(capsule))}


def outline(text, limit):
    found = []
    fence = None
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if m:
            mark, rest = m.groups()
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence) and not rest.strip():
                fence = None
            continue
        if fence is not None:
            continue
        m = re.match(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$", line)
        if m:
            found.append({"line": i, "level": len(m.group(1)), "heading": m.group(2)[:240]})
            if len(found) >= limit:
                break
    return found


def execute(r, task, raw, confirmation, explicit=None):
    p = plan(r, task, raw, explicit)
    check_confirm(p["approval_sha256"], confirmation)
    t = raw.decode("utf-8")
    if p["builtin"] == "count":
        result = {"lines": len(t.splitlines()), "words": len(WORD.findall(t)), "characters": len(t)}
    elif p["builtin"] == "outline":
        result = outline(t, p["limit"])
    else:
        counts = Counter(x.casefold() for x in WORD.findall(t) if 2 <= len(x) <= 48)
        result = [{"term": x, "count": n} for x, n in
                  sorted(counts.items(), key=lambda y: (-y[1], y[0]))[:p["limit"]]]
    return {"plan": p, "result": result, "attribution": ATTR}


def safe_read(path, cap):
    with Path(path).open("rb") as stream:
        raw = stream.read(cap + 1)
    if len(raw) > cap:
        raise ValueError("File exceeds its size limit.")
    return raw


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="command", required=True)
    review_p = s.add_parser("review"); review_p.add_argument("manifest")
    install_p = s.add_parser("install")
    install_p.add_argument("manifest"); install_p.add_argument("receipt"); install_p.add_argument("--confirm", required=True)
    for command in ("plan", "run"):
        q = s.add_parser(command); q.add_argument("receipt"); q.add_argument("task"); q.add_argument("--action")
        if command == "run":
            q.add_argument("--confirm", required=True)
    a = p.parse_args(argv)
    try:
        if a.command == "review":
            out = review(safe_read(a.manifest, MAX_MANIFEST))
        elif a.command == "install":
            out = install(safe_read(a.manifest, MAX_MANIFEST), a.confirm)
            with Path(a.receipt).open("xb") as f:
                f.write(encode(out) + b"\n")
        else:
            installed = receipt(safe_read(a.receipt, MAX_MANIFEST * 2))
            document = sys.stdin.buffer.read(MAX_TEXT + 1)
            if a.command == "plan":
                out = plan(installed, a.task, document, a.action)
            else:
                out = execute(installed, a.task, document, a.confirm, a.action)
    except (ValueError, OSError, RecursionError) as e:
        p.exit(2, f"panelquilt: {e}\n")
    print(json.dumps(out, indent=2, ensure_ascii=True, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
