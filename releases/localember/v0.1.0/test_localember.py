"""Offline CLI and socket-level workflows; set LOCALEMBER_MODEL for real graph tests."""
import http.client
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import localember as e

SOURCE=Path(__file__).resolve().parent
MODEL=os.environ.get("LOCALEMBER_MODEL")

class MockRuntime:
    startup_ms=10
    def generate(self,request):
        return {"results":[{"text":text} for text in request.prompts]}

class Contract(unittest.TestCase):
    def test_validation(self):
        self.assertEqual(e.validate({"prompts":["ö"],"max_new_tokens":1}).prompts,("ö",))
        for value in [True,-1,0,49,1.0]:
            with self.assertRaises(ValueError): e.validate({"prompts":["hi"],"max_new_tokens":value})
        for text in [""," ","a"*1025,"<|im_start|>",42]:
            with self.assertRaises(ValueError): e.validate({"prompts":[text],"max_new_tokens":1})

    def test_unknown_and_duplicate_fields(self):
        with self.assertRaises(ValueError): e.read_json(b'{"prompts":[],"prompts":[]}')
        with self.assertRaises(ValueError): e.validate({"prompts":["hi"],"max_new_tokens":1,"file":"x"})

    def test_missing_and_bad_hash(self):
        import hashlib
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)
            lock={"files":{n:{"bytes":1,"sha256":hashlib.sha256(b"x").hexdigest()} for n in ("model_quantized.onnx","tokenizer.json")}}
            (p/"model-lock.json").write_text(json.dumps(lock))
            with patch.object(e,"ROOT",p):
                with self.assertRaisesRegex(ValueError,"missing regular"): e.verified_bytes(p)
                (p/"model_quantized.onnx").write_bytes(b"y")
                with self.assertRaisesRegex(ValueError,"checksum mismatch"): e.verified_bytes(p)
                (p/"model_quantized.onnx").write_bytes(b"x")
                (p/"tokenizer.json").write_bytes(b"x")
                self.assertEqual(e.verified_bytes(p)["model_quantized.onnx"],b"x")

    def test_bad_cli_before_model_load(self):
        with tempfile.TemporaryDirectory() as root:
            req=Path(root)/"request.json";req.write_text('{"prompts":["hi"],"max_new_tokens":100}')
            p=subprocess.run([sys.executable,str(SOURCE/"localember.py"),"--model-dir",root,"generate",str(req)],capture_output=True,text=True,check=False)
            self.assertEqual(p.returncode,1)
            self.assertIn("max_new_tokens",p.stderr)

class Endpoint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=e.LocalServer(("127.0.0.1",0),MockRuntime())
        cls.t=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.t.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.t.join(2)

    def call(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=3)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse()
            return r.status,json.loads(r.read())
        finally: c.close()

    def test_non_loopback_refuses_binding(self):
        with self.assertRaisesRegex(ValueError,"loopback"): e.LocalServer(("0.0.0.0",0),MockRuntime())

    def test_ready(self):
        self.assertEqual(self.call("GET","/health")[0],200)
        self.assertEqual(self.call("GET","/nothing")[0],404)

    def test_origin_or_wrong_host(self):
        self.assertEqual(self.call("GET","/health",headers={"Origin":"https://example.org"})[0],403)
        self.assertEqual(self.call("GET","/health",headers={"Host":"example.org"})[0],403)

    def test_json_protocol(self):
        doc=json.dumps({"prompts":["hi","test"],"max_new_tokens":2})
        content={"Content-Type":"application/json"}
        code,payload=self.call("POST","/generate",doc,content)
        self.assertEqual(code,200)
        self.assertEqual([row["text"] for row in payload["results"]],["hi","test"])
        self.assertEqual(self.call("POST","/generate",doc)[0],415)
        self.assertEqual(self.call("POST","/generate","not json",content)[0],400)
        self.assertEqual(self.call("POST","/generate","x"*(e.MAX_JSON+1),content)[0],413)

@unittest.skipUnless(MODEL,"set LOCALEMBER_MODEL for pinned open-weight integration")
class ActualModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime=e.Runtime(Path(MODEL),2)

    def test_real_cli(self):
        p=subprocess.run([sys.executable,str(SOURCE/"localember.py"),"--model-dir",MODEL,
                          "generate",str(SOURCE/"example.json")],capture_output=True,text=True,check=False,timeout=30)
        self.assertEqual(p.returncode,0,p.stderr)
        out=json.loads(p.stdout)
        self.assertGreater(out["startup_ms"],0)
        self.assertEqual(out["results"][0]["text"],"A solar panel is a device that converts sunlight into electricity.")
        self.assertEqual(out["results"][0]["stop_reason"],"stop")
        self.assertEqual(out["results"][1]["stop_reason"],"length")

    def test_real_one_at_a_time_matches_batch(self):
        obj=e.read_json((SOURCE/"example.json").read_bytes())
        queued=self.runtime.generate(e.validate(obj))["results"]
        separately=[self.runtime.generate(e.validate(dict(obj,prompts=[text])))["results"][0] for text in obj["prompts"]]
        self.assertEqual(queued,separately)

    def test_actual_serving(self):
        s=e.LocalServer(("127.0.0.1",0),self.runtime)
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        c=http.client.HTTPConnection("127.0.0.1",s.server_port,timeout=10)
        try:
            c.request("POST","/generate",(SOURCE/"example.json").read_bytes(),{"Content-Type":"application/json"})
            r=c.getresponse(); data=json.loads(r.read())
            self.assertEqual(r.status,200)
            self.assertEqual(len(data["results"]),2)
            self.assertTrue(all(x["generated_tokens"]>0 for x in data["results"]))
        finally: c.close();s.shutdown();s.server_close();t.join(2)

if __name__=="__main__":
    unittest.main()
