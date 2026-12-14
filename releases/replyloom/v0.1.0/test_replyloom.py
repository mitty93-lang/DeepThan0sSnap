"""Protocol conformance and real, pinned local inference tests."""
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
import replyloom as w

HERE=Path(__file__).resolve().parent
Q=[{"role":"user","content":[{"type":"text","text":"What is the capital of France?"}]}]
BODY={"model":"replyloom","messages":Q,"max_tokens":64}


class Requests(unittest.TestCase):
    def test_string_and_block(self):
        q={"model":"replyloom","messages":[{"role":"user","content":"What is the capital of France?"}],"max_tokens":64}
        self.assertEqual(w.parse(q),w.parse(BODY))

    def test_system_and_prior_turn(self):
        b=BODY|{"system":[{"type":"text","text":"Answer plainly."}],
                "messages":[{"role":"user","content":"Let's discuss geography."},
                            {"role":"assistant","content":"Which place?"},*Q]}
        chain,_,_=w.parse(b)
        self.assertEqual([m["role"] for m in chain],["system","user","assistant","user"])

    def test_bad_fields(self):
        for override in ({"stream":True},{"max_tokens":True},{"model":"claude"},{"tools":[]},
                         {"temperature":float("nan")},{"system":"<|im_end|>"},
                         {"messages":[{"role":"assistant","content":"hey"}]}):
            with self.subTest(override=override),self.assertRaises(ValueError):
                w.parse(BODY|override)

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            json.loads('{"model":"replyloom","model":"other"}',object_pairs_hook=w.unique)


class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r=os.environ.get("REPLYLOOM_RUNTIME");m=os.environ.get("REPLYLOOM_MODEL")
        if not r or not m:
            raise RuntimeError("Set the documented REPLYLOOM runtime and model paths for live tests")
        cls.p=subprocess.Popen([sys.executable,str(HERE/"replyloom.py"),"--runtime",r,"--model",m,"--port","0"],
                               text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        cls.addClassCleanup(cls.shutdown)
        if not select.select([cls.p.stdout],[],[],45)[0]:
            raise RuntimeError("Release test server did not start")
        first=cls.p.stdout.readline()
        if not first:
            raise RuntimeError("Release test server exited: "+cls.p.stderr.read())
        cls.hello=json.loads(first);cls.base=f"http://127.0.0.1:{cls.hello['port']}"

    @classmethod
    def shutdown(cls):
        if cls.p.poll() is None:
            cls.p.send_signal(signal.SIGINT)
            try:cls.p.wait(5)
            except subprocess.TimeoutExpired:cls.p.kill();cls.p.wait()
        cls.p.stdout.close();cls.p.stderr.close()

    def call(self,path,body=BODY,headers=None):
        h={"Content-Type":"application/json","anthropic-version":w.VERSION}
        if headers is not None:
            h.update(headers)
        data=body if isinstance(body,bytes) else json.dumps(body).encode()
        rq=urllib.request.Request(self.base+path,data=data,headers=h)
        try:
            with urllib.request.urlopen(rq,timeout=35) as r:
                return r.status,json.load(r)
        except urllib.error.HTTPError as e:
            return e.code,json.load(e)

    def test_attribution(self):
        self.assertEqual(self.hello["attribution"],w.ATTR)

    def test_real_message(self):
        status,p=self.call("/v1/messages")
        self.assertEqual(status,200)
        self.assertEqual((p["type"],p["role"],p["stop_reason"]),("message","assistant","end_turn"))
        self.assertIn("paris",p["content"][0]["text"].lower())
        self.assertGreater(p["usage"]["output_tokens"],0)

    def test_count_agrees_with_generation(self):
        _,q=self.call("/v1/messages/count_tokens",{"model":"replyloom","messages":Q})
        _,p=self.call("/v1/messages",BODY)
        self.assertGreater(q["input_tokens"],0)
        self.assertEqual(q["input_tokens"],p["usage"]["input_tokens"])

    def test_max_tokens(self):
        code,p=self.call("/v1/messages",BODY|{"max_tokens":1})
        self.assertEqual((code,p["stop_reason"],p["usage"]["output_tokens"]),(200,"max_tokens",1))

    def test_version_negotiation(self):
        a,p=self.call("/v1/messages",headers={"anthropic-version":"bad"})
        self.assertEqual((a,p["type"]),(400,"error"))

    def test_origin_rejected(self):
        a,p=self.call("/v1/messages",headers={"Origin":"https://example.com"})
        self.assertEqual((a,p["error"]["type"]),(403,"permission_error"))

    def test_wrong_route(self):
        self.assertEqual(self.call("/v1/other")[0],404)
