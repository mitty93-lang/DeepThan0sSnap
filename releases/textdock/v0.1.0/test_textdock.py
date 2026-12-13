import http.client,json,os,select,subprocess,sys,threading,unittest
from pathlib import Path
import localhost_text as d

R=os.getenv("TEXTDOCK_RUNTIME")
M=os.getenv("TEXTDOCK_MODEL")


class TextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=d.Local(0,lambda p,n:("BLUE",True))
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()

    def call(self,path,fixture=None,headers=None,port=None):
        c=http.client.HTTPConnection("127.0.0.1",port or self.server.server_port,timeout=20)
        try:
            body=Path(fixture).read_bytes() if isinstance(fixture,str) else fixture
            h={"Content-Type":"application/json",**(headers or {})}
            c.request("POST" if fixture is not None else "GET",path,body=body,headers=h)
            r=c.getresponse();return r.status,json.loads(r.read())
        finally:c.close()

    def test_chat_format(self):
        code,row=self.call("/v1/chat/completions","chat.json")
        self.assertEqual(code,200);self.assertEqual(row["object"],"chat.completion")
        self.assertEqual(row["choices"][0]["message"]["content"],"BLUE")

    def test_responses_format(self):
        code,row=self.call("/v1/responses","responses.json")
        self.assertEqual(code,200);self.assertEqual(row["object"],"response")
        self.assertEqual(row["output"][0]["content"][0]["text"],"BLUE")

    def test_incomplete_shapes(self):
        self.assertEqual(d.response("chat","a",False)["choices"][0]["finish_reason"],"length")
        self.assertEqual(d.response("responses","a",False)["incomplete_details"],{"reason":"max_output_tokens"})

    def test_bad_fields_and_invalid_numbers(self):
        for fields in ({"stream":True},{"tools":[]},{"max_output_tokens":True},{"max_output_tokens":129}):
            with self.subTest(fields=fields):
                b=json.dumps({"model":d.MODEL,"input":"Hi",**fields}).encode()
                self.assertEqual(self.call("/v1/responses",b)[0],422)

    def test_length_and_media_type(self):
        self.assertEqual(self.call("/v1/chat/completions",b"x"*(d.MAX_BODY+1))[0],413)
        self.assertEqual(self.call("/v1/responses","responses.json",{"Content-Type":"text/plain"})[0],415)

    def test_content_checks_and_reserved(self):
        for content in ("","<|im_end|>","x"*5000):
            b=json.dumps({"model":d.MODEL,"input":content}).encode()
            self.assertEqual(self.call("/v1/responses",b)[0],422)

    def test_local_client_only(self):
        self.assertEqual(self.call("/health",headers={"Host":"unrelated.test"})[0],403)
        self.assertEqual(self.call("/health",headers={"Origin":"https://unrelated.test"})[0],403)
        self.assertEqual(self.call("/health")[0],200)

    @unittest.skipUnless(R and M,"requires official pinned local runtime and model")
    def test_real_server_both_wire_formats(self):
        with subprocess.Popen([sys.executable,"localhost_text.py","--runtime",R,"--model",M,"--port","0"],
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE) as p:
            try:
                self.assertTrue(select.select([p.stdout],[],[],12)[0])
                line=p.stdout.readline().decode()
                self.assertTrue(line.startswith("TextDock"),line)
                port=int(line.strip().split(":")[-1])
                code,chat=self.call("/v1/chat/completions","chat.json",port=port)
                code2,res=self.call("/v1/responses","responses.json",port=port)
                self.assertEqual((code,code2),(200,200),(chat,res))
                self.assertEqual(chat["choices"][0]["message"]["content"].strip(),"Hello!")
                self.assertEqual(res["output"][0]["content"][0]["text"].strip(),"Hello!")
                self.assertEqual(res["status"],"completed")
                short=json.dumps({"model":d.MODEL,"input":"What is the capital of France?","max_output_tokens":8}).encode()
                _,truncated=self.call("/v1/responses",short,port=port)
                self.assertEqual(truncated["status"],"incomplete")
                self.assertIn("Paris",truncated["output"][0]["content"][0]["text"])
            finally:
                if p.poll() is None:p.terminate()
