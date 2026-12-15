import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
D=Path(__file__).resolve().parent
F=D/'example-chat.json'
def cli(mode='chat',file=F,alias='sample-messages',extra=()):
    return subprocess.run([sys.executable,'-I',str(D/'messagetape.py'),mode,str(file),'--target-model',alias,*extra],capture_output=True,text=True)
class Tests(unittest.TestCase):
    def test_exact_translation(self):
        r=cli();self.assertEqual(r.returncode,0)
        d=json.loads(r.stdout);self.assertEqual(d,dict(model='sample-messages',max_tokens=32,system='Answer with library hours only.',messages=[
            dict(role='user',content='When does the café open?'),dict(role='assistant',content='09:00 on Monday.\nClosed on Sunday.'),dict(role='user',content='And the west room?  ')]))
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'m.json';f.write_text(cli().stdout)
            r=cli('messages',f,'sample-chat');self.assertEqual(json.loads(r.stdout),json.loads(F.read_text()))
    def test_digest(self):
        a=json.loads(cli(extra=('--receipt-only',)).stdout)
        self.assertNotIn('messages',a);self.assertEqual(a['turns'],3)
        o=json.loads(F.read_text());b=dict(system=o['messages'][0]['content'],turns=o['messages'][1:],max_tokens=32)
        self.assertEqual(a['content_sha256'],hashlib.sha256(json.dumps(b,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest())
    def alter(self,fn):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.json';d=json.loads(F.read_text());fn(d);p.write_text(json.dumps(d));return cli(file=p)
    def test_tool_request_denied(self):
        r=self.alter(lambda d:d.update(tools=[]));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_image_block_denied(self):
        r=self.alter(lambda d:d['messages'][-1].update(content=[{'type':'image'}]));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_sequence_denied(self):
        r=self.alter(lambda d:d['messages'][2].update(role='user'));self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_model_required_and_exact(self):
        r=cli(alias='bad space');self.assertEqual((r.returncode,r.stdout),(2,''))
