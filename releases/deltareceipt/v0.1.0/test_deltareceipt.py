import hashlib,json
from pathlib import Path
import subprocess,sys,unittest
from deltareceipt import validate
R=Path(__file__).resolve().parent
raw=(R/'example.sse').read_bytes()
meta=(R/'metadata.json').read_bytes()
class Tests(unittest.TestCase):
    def test_golden(self):
        a=validate(raw,meta)
        self.assertEqual(a['completion_sha256'],hashlib.sha256('Café hours.'.encode()).hexdigest())
        self.assertEqual((a['completion_utf8_bytes'],a['data_events'],a['usage']['total_tokens']),(12,4,7))
        self.assertNotIn("fixture.",json.dumps(a));self.assertNotIn("not reported",json.dumps(a))
    def test_multiline_crlf(self):
        b=raw.replace(b'"choices":[],"usage"',b'"choices":[],\ndata: "usage"').replace(b'\n',b'\r\n')
        self.assertEqual(validate(b,meta)['completion_utf8_bytes'],12)
    def test_no_usage(self):
        b=b'\n\n'.join(block for block in raw.split(b'\n\n') if b'"usage"' not in block)
        self.assertIsNone(validate(b,meta)['usage'])
    def test_usage_id_and_termination(self):
        variants=[raw.replace(b'"total_tokens":7',b'"total_tokens":8'),raw.replace(b'"id":"demo"',b'"id":"other"',1),
                  raw.replace(b'data: [DONE]',b''),raw+b'data: [DONE]\n\n',raw.rstrip(b'\n')]
        for b in variants:
            with self.assertRaises(ValueError):validate(b,meta)
    def test_region_mismatch_and_tools_refused(self):
        for data,m in ((raw,meta.replace(b'"region":"us-east-1"',b'"region":"cn-beijing"')),
                       (raw.replace(b'"reasoning_content"',b'"tool_calls"'),meta)):
            with self.assertRaises(ValueError):validate(data,m)
    def test_cli(self):
        cmd=[sys.executable,str(R/'deltareceipt.py')]
        a=subprocess.run(cmd+[str(R/'example.sse'),str(R/'metadata.json')],check=True,capture_output=True)
        self.assertEqual(a.stdout,(R/'EXPECTED.json').read_bytes())
        a=subprocess.run(cmd+[str(R/'missing'),str(R/'metadata.json')],capture_output=True)
        self.assertEqual((a.returncode,a.stdout),(2,b''))
