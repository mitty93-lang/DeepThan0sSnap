import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from messagespool import audit

D=Path(__file__).parent


class Tests(unittest.TestCase):
    def setUp(self):
        self.b=(D/"example.sse").read_bytes()
    def test_independent_text_digest_and_counters(self):
        r=audit(self.b,True)
        s="Check the café display."
        self.assertEqual(r["blocks"][0]["text"],s)
        self.assertEqual(r["blocks"][0]["sha256"],hashlib.sha256(s.encode()).hexdigest())
        self.assertEqual(r["blocks"][0]["utf8_bytes"],24)
        self.assertEqual(r["blocks"][1]["text"],"The label is ready.")
        self.assertEqual(r["usage"],{"input_tokens":12,"output_tokens":9})
        self.assertEqual(r["events_seen"],10)
    def test_cumulative_not_sum(self):
        b=self.b.replace(b"event: message_delta\n",b'event: message_delta\ndata: {"type":"message_delta","delta":{"stop_reason":null},"usage":{"output_tokens":4}}\n\nevent: message_delta\n',1)
        self.assertEqual(audit(b)["usage"]["output_tokens"],9)
        with self.assertRaisesRegex(ValueError,"decreasing"):
            audit(b.replace(b'"output_tokens":9',b'"output_tokens":3'))
    def test_eof_open_block_error(self):
        with self.assertRaisesRegex(ValueError,"unterminated"):
            audit(self.b+b"event: message_start")
        with self.assertRaisesRegex(ValueError,"separator"):
            audit(self.b.rstrip(b"\n")+b"\n")
        with self.assertRaisesRegex(ValueError,"complete message_stop"):
            audit(self.b.split(b"event: message_stop")[0])
        wrong=self.b.replace(b'"content_block_stop","index":0',b'"content_block_stop","index":1')
        with self.assertRaisesRegex(ValueError,"unexpected content block stop"):
            audit(wrong)
    def test_error_and_unsupported_event(self):
        stop=b"event: message_stop"
        b=self.b.replace(stop,b'event: error\ndata: {"type":"error","error":{"message":"private text"}}\n\n'+stop)
        with self.assertRaisesRegex(ValueError,"provider reported an error"):
            audit(b)
        with self.assertRaisesRegex(ValueError,"unsupported content block"):
            audit(self.b.replace(b'"type":"text","text":""',b'"type":"tool_use","text":""'))
    def test_crlf_and_no_plain_text_by_default(self):
        r=audit(self.b.replace(b"\n",b"\r\n"))
        self.assertEqual(r["blocks"],audit(self.b)["blocks"])
        self.assertNotIn("display",json.dumps(r))
    def test_exact_cli(self):
        result=subprocess.check_output([sys.executable,str(D/"messagespool.py"),str(D/"example.sse")])
        self.assertEqual(result,(D/"EXPECTED.json").read_bytes())

if __name__=="__main__":
    unittest.main()
