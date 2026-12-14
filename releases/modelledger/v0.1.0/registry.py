"""ModelLedger: validate and serve local model-discovery snapshots."""
import argparse
from datetime import date
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, unquote, urlsplit

MAX_BYTES = 2 * 1024 * 1024
MAX_MODELS = 2000
ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}", re.ASCII)
TOKEN = re.compile(r"[a-zA-Z0-9_-]{32,128}", re.ASCII)
MODALITIES = {"text", "image", "audio", "video", "embedding"}
PROTOCOLS = {"chat_completions", "responses", "embeddings", "local"}
FIELDS = {"id", "name", "owned_by", "context_window", "max_output_tokens",
          "input_modalities", "output_modalities", "effort", "protocols", "provenance"}


class Invalid(ValueError):
    pass


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid(f"Duplicate JSON field: {key!r}")
        obj[key] = value
    return obj


def load_rows(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise Invalid("Registry exceeds 2 MiB.")
    try:
        raw = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        raise Invalid("Registry must be UTF-8 JSON.") from e
    if not isinstance(raw, dict) or set(raw) != {"version", "models"} or type(raw["version"]) is not int or raw["version"] != 1:
        raise Invalid("Registry needs version 1 and a models list.")
    if not isinstance(raw["models"], list) or len(raw["models"]) > MAX_MODELS:
        raise Invalid(f"Registry supports up to {MAX_MODELS} models.")
    results = {}
    for index, row in enumerate(raw["models"], 1):
        try:
            model = validate(row)
            model_id = model["id"]
            if model_id.casefold() in results:
                raise Invalid("Duplicate model identifier, ignoring case.")
            results[model_id.casefold()] = model
        except Invalid as e:
            raise Invalid(f"Model entry {index}: {e}") from e
    return tuple(results[key] for key in sorted(results))


def short(value):
    return isinstance(value, str) and 0 < len(value) <= 200 and value == value.strip() and value.isprintable()


def choices(value, allowed):
    return (isinstance(value, list) and bool(value) and all(isinstance(v, str) and v in allowed for v in value)
            and len(set(value)) == len(value))


def validate(row):
    if not isinstance(row, dict) or set(row) - FIELDS:
        raise Invalid("Unexpected model field. Use only documented metadata fields.")
    if not isinstance(row.get("id"), str) or not ID.fullmatch(row["id"]):
        raise Invalid("Invalid model ID.")
    for key in ("name", "owned_by"):
        if not short(row.get(key)):
            raise Invalid(f"Provide a non-empty printable {key}.")
    for key in ("context_window", "max_output_tokens"):
        if key in row and (type(row[key]) is not int or not 1 <= row[key] <= 10_000_000):
            raise Invalid(f"{key} must be an integer from 1 through 10000000.")
    if (row.get("max_output_tokens", 0) > row.get("context_window", 10_000_000)):
        raise Invalid("Output allowance exceeds context window.")
    for key in ("input_modalities", "output_modalities"):
        if not choices(row.get(key), MODALITIES):
            raise Invalid(f"{key} must list distinct supported modalities.")
    if "effort" in row and not choices(row["effort"], {"minimal", "low", "medium", "high", "xhigh", "max"}):
        raise Invalid("effort must list distinct supported effort levels.")
    protocols = row.get("protocols")
    if not isinstance(protocols, dict) or not protocols or set(protocols) - PROTOCOLS:
        raise Invalid("Provide a non-empty map of documented protocols.")
    if any(not choices(v, {"generate", "stream", "structured_output", "embed", "tool_calling"}) for v in protocols.values()):
        raise Invalid("Protocol capabilities must be distinct recognized labels.")
    prov = row.get("provenance")
    if (not isinstance(prov, dict) or set(prov) != {"source", "verified_on"} or
            not short(prov["source"]) or not isinstance(prov["verified_on"], str)):
        raise Invalid("Provenance needs source and verified_on.")
    try:
        loc = urlsplit(prov["source"])
        if (loc.scheme != "https" or not loc.hostname or loc.username is not None or loc.password is not None
                or loc.query or loc.fragment or not re.fullmatch(r"[A-Za-z0-9.-]+", loc.hostname)):
            raise ValueError
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", prov["verified_on"]):
            raise ValueError
        date.fromisoformat(prov["verified_on"])
    except ValueError as e:
        raise Invalid("Use a public HTTPS source without credentials, query or fragment, and a valid YYYY-MM-DD date.") from e
    return dict(row, object="model")


def encode(obj):
    return (json.dumps(obj, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def listing(rows, input_kind=None, protocol=None):
    return {"object": "list", "data": [r for r in rows
            if (not input_kind or input_kind in r["input_modalities"])
            and (not protocol or protocol in r["protocols"])]}


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(6)
        super().setup()

    def log_message(self, *_):
        pass

    def reply(self, status, obj=None, cache=False):
        body = encode(obj) if obj is not None else b""
        etag = '"' + hashlib.sha256(body).hexdigest() + '"' if cache else None
        if etag and self.headers.get("If-None-Match") == etag:
            status, body = 304, b""
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "private, no-cache" if cache else "no-store")
        self.send_header("Connection", "close")
        self.send_header("X-Content-Type-Options", "nosniff")
        if status != 304:
            self.send_header("Content-Length", str(len(body)))
        if etag:
            self.send_header("ETag", etag)
        if status == 401:
            self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()
        self.wfile.write(body)

    def allow(self):
        port = self.server.server_port
        if self.headers.get_all("Host") not in ([f"127.0.0.1:{port}"], [f"localhost:{port}"]) or self.headers.get("Origin") is not None:
            self.reply(403, {"error": "Direct localhost API clients only."})
            return False
        values = self.headers.get_all("Authorization")
        expected = "Bearer " + self.server.token
        if (not values or len(values) != 1 or not values[0].isascii() or
                not hmac.compare_digest(values[0], expected)):
            self.reply(401, {"error": "Bearer authorization required."})
            return False
        return True

    def do_GET(self):
        if not self.allow():
            return
        if len(self.path) > 2048:
            self.reply(414, {"error": "Request URI too long."})
            return
        try:
            url = urlsplit(self.path)
            if url.scheme or url.netloc or url.fragment:
                raise Invalid
            filters = parse_qs(url.query, keep_blank_values=True, strict_parsing=True, max_num_fields=2)
            if set(filters) - {"input", "protocol"} or any(len(v) != 1 for v in filters.values()):
                raise Invalid
            kind = filters.get("input", [None])[0]
            protocol = filters.get("protocol", [None])[0]
            if "input" in filters and kind not in MODALITIES or "protocol" in filters and protocol not in PROTOCOLS:
                raise Invalid
        except ValueError:
            self.reply(400, {"error": "Invalid model query."})
            return
        if url.path in ("/models", "/v1/models"):
            self.reply(200, listing(self.server.rows, kind, protocol), cache=True)
            return
        for prefix in ("/models/", "/v1/models/"):
            if url.path.startswith(prefix) and not filters:
                model_id = unquote(url.path[len(prefix):])
                if ID.fullmatch(model_id):
                    row = self.server.by_id.get(model_id)
                    if row:
                        self.reply(200, row, cache=True)
                        return
                break
        self.reply(404, {"error": "Model or route not found."})

    def do_POST(self):
        if self.allow():
            self.reply(405, {"error": "Registry is read-only over HTTP."})


class Server(HTTPServer):
    def __init__(self, port, rows, token):
        self.rows = rows
        self.by_id = {r["id"]: r for r in rows}
        self.token = token
        super().__init__(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["validate", "export", "serve"])
    parser.add_argument("registry")
    parser.add_argument("--port", type=int, default=8770)
    arg = parser.parse_args()
    try:
        rows = load_rows(arg.registry)
        if arg.command == "validate":
            print(f"Valid registry: {len(rows)} models")
        elif arg.command == "export":
            sys.stdout.buffer.write(encode(listing(rows)))
        else:
            token = os.environ.get("MODELLEDGER_TOKEN", "")
            if not TOKEN.fullmatch(token):
                raise Invalid("Set MODELLEDGER_TOKEN to 32–128 URL-safe ASCII characters.")
            with Server(arg.port, rows, token) as service:
                print(f"ModelLedger listening on http://127.0.0.1:{service.server_port}", flush=True)
                service.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError, Invalid) as error:
        print(str(error), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
