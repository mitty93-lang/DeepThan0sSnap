import copy
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from registry import Invalid, MAX_BYTES, Server, encode, listing, load_rows, validate

KEY = "modelledger-test-token-not-a-secret-01"


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_rows("example.json")
        cls.service = Server(0, cls.rows, KEY)
        cls.thread = threading.Thread(target=cls.service.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.service.shutdown()
        cls.service.server_close()
        cls.thread.join()

    def fetch(self, route, auth=KEY, headers=None, method="GET"):
        h = dict(headers or {})
        if auth:
            h["Authorization"] = f"Bearer {auth}"
        c = http.client.HTTPConnection("127.0.0.1", self.service.server_port, timeout=5)
        try:
            c.request(method, route, headers=h)
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def test_live_list(self):
        for route in ("/models", "/v1/models"):
            code, _, body = self.fetch(route)
            self.assertEqual(code, 200)
            self.assertEqual(body, encode(listing(self.rows)))

    def test_auth(self):
        for key in ("", "wrong-token", "É" + KEY):
            self.assertEqual(self.fetch("/models", key)[0], 401)
        self.assertEqual(self.fetch("/models", None)[1]["WWW-Authenticate"], "Bearer")

    def test_filters(self):
        result = json.loads(self.fetch("/models?input=audio&protocol=local")[2])
        self.assertEqual([row["id"] for row in result["data"]], ["pocketsphinx-en-us"])
        self.assertEqual(json.loads(self.fetch("/models?protocol=responses")[2])["data"], [])

    def test_bad_filters(self):
        for q in ("input=", "foo=audio", "input=invalid", "input=text&input=audio",
                  "protocol=bad", "x", "input=audio&protocol=local&other=third"):
            with self.subTest(q=q):
                self.assertEqual(self.fetch("/models?" + q)[0], 400)

    def test_single_record(self):
        self.assertEqual(self.fetch("/v1/models/cmu-flite-slt")[0], 200)
        self.assertEqual(self.fetch("/models/absent")[0], 404)
        self.assertEqual(self.fetch("/models/%2F")[0], 404)

    def test_read_only(self):
        self.assertEqual(self.fetch("/models", method="POST")[0], 405)

    def test_cache_and_authorization(self):
        _, headers, _ = self.fetch("/models")
        h = {"If-None-Match": headers["ETag"]}
        status, headers, body = self.fetch("/models", headers=h)
        self.assertEqual((status, body), (304, b""))
        self.assertNotIn("Content-Length", headers)
        self.assertEqual(self.fetch("/models", None, h)[0], 401)
        self.assertEqual(self.fetch("/models?input=audio", headers=h)[0], 200)

    def test_origin_and_host(self):
        self.assertEqual(self.fetch("/models", headers={"Origin": "null"})[0], 403)
        self.assertEqual(self.fetch("/models", headers={"Host":"example.org"})[0], 403)

    def test_valid_limits_and_effort(self):
        r = json.loads(Path("example.json").read_text())["models"][0]
        r.update(context_window=2000,max_output_tokens=500,effort=["low","high"])
        self.assertEqual(validate(r)["effort"], ["low", "high"])
        for a,b in ((True,1),(2000,2001),(0,1)):
            with self.subTest(a=a,b=b), self.assertRaises(Invalid):
                validate(dict(r,context_window=a,max_output_tokens=b))

    def test_unexpected_metadata(self):
        r = json.loads(Path("example.json").read_text())["models"][0]
        for extra in ({"token":"test"}, {"input_modalities":[]}, {"input_modalities":["audio","audio"]},
                      {"provenance":{"source":"https://name:secret@example.org/","verified_on":"2026-12-13"}},
                      {"provenance":{"source":"https://example.org/?sig=x","verified_on":"2026-12-13"}},
                      {"provenance":{"source":"https://example.org","verified_on":"2026-13-42"}}):
            with self.subTest(extra=extra), self.assertRaises(Invalid):
                validate(dict(r, **extra))

    def test_bad_registry_files(self):
        raw = json.loads(Path("example.json").read_text())
        dup = copy.deepcopy(raw)
        dup["models"][0]["id"] = dup["models"][1]["id"].upper()
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"registry"
            for b in (b'{"version":1,"version":1,"models":[]}', b'{"version":true,"models":[]}',
                      b'\xf0', b' '* (MAX_BYTES + 1), json.dumps(dup).encode()):
                with self.subTest(length=len(b)):
                    path.write_bytes(b)
                    with self.assertRaises(Invalid):
                        load_rows(path)

    def test_cli(self):
        cmd = [sys.executable, "registry.py"]
        self.assertIn(b"2 models", subprocess.check_output(cmd+["validate","example.json"]))
        self.assertEqual(subprocess.check_output(cmd+["export","example.json"]),encode(listing(self.rows)))
        env = dict(os.environ, MODELLEDGER_TOKEN="short")
        proc = subprocess.run(cmd+["serve","example.json","--port","0"],env=env,capture_output=True,timeout=5)
        self.assertEqual(proc.returncode,2)

    def test_live_cli(self):
        with subprocess.Popen([sys.executable,"registry.py","serve","example.json","--port","0"],
                              env=dict(os.environ, MODELLEDGER_TOKEN=KEY), stdout=subprocess.PIPE) as child:
            try:
                import select
                self.assertTrue(select.select([child.stdout],[],[],5)[0])
                port = int(child.stdout.readline().decode().strip().split(":")[-1])
                client = http.client.HTTPConnection("127.0.0.1",port,timeout=5)
                try:
                    client.request("GET","/v1/models",headers={"Authorization":"Bearer "+KEY})
                    res=client.getresponse()
                    self.assertEqual(res.status,200)
                    self.assertEqual(res.read(),encode(listing(self.rows)))
                finally:
                    client.close()
            finally:
                child.terminate()
