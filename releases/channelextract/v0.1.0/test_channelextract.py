import hashlib,json,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
R=Path(__file__).resolve().parent
F=R/'channels.wav'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Tests(unittest.TestCase):
    def tmp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);return Path(d.name)
    def cli(self,out,ch='right',f=F,pin=None):
        return subprocess.run([sys.executable,'-I',str(R/'channelextract.py'),str(f),str(out),'--channel',ch,'--input-sha256',pin or digest(f)],capture_output=True,text=True)
    def oracle(self,ch,expected):
        p=self.tmp()/'out.wav';r=self.cli(p,ch);self.assertEqual(r.returncode,0,r.stderr)
        v=json.loads(r.stdout)
        with wave.open(str(p)) as w:
            self.assertEqual((w.getnchannels(),w.getnframes(),w.getframerate(),w.getsampwidth()),(1,5,16000,3))
            b=w.readframes(5)
        self.assertEqual([int.from_bytes(b[i:i+3],'little',signed=True) for i in range(0,len(b),3)],expected)
        self.assertEqual(v['output_sha256'],digest(p))
        blob=p.read_bytes()
        self.assertEqual((len(blob),int.from_bytes(blob[4:8],'little'),int.from_bytes(blob[40:44],'little'),blob[-1]),(60,52,15,0))

    def test_right_exact(self):self.oracle('right',[-1,-8388608,-125,257,0])
    def test_left_exact(self):self.oracle('left',[1,8388607,100,0,-7])
    def test_wrong_digest(self):
        p=self.tmp()/'out.wav';r=self.cli(p,pin='0'*64);self.assertEqual((r.returncode,r.stdout,p.exists()),(2,'',False))
    def test_existing(self):
        p=self.tmp()/'out.wav';p.write_bytes(b'previous');r=self.cli(p)
        self.assertEqual((r.returncode,r.stdout,p.read_bytes()),(2,'',b'previous'))
    def test_truncated(self):
        d=self.tmp();p=d/'bad.wav';p.write_bytes(F.read_bytes()[:-1]);q=d/'out.wav';r=self.cli(q,f=p)
        self.assertEqual((r.returncode,r.stdout,q.exists()),(2,'',False))
    def test_already_mono_rejected(self):
        d=self.tmp();p=d/'a.wav';self.assertEqual(self.cli(p).returncode,0)
        q=d/'b.wav';r=self.cli(q,f=p);self.assertEqual((r.returncode,q.exists()),(2,False))
    def test_repeat_reproducible(self):
        d=self.tmp();x=d/'x.wav';y=d/'y.wav';self.assertEqual(self.cli(x).returncode,0);self.assertEqual(self.cli(y).returncode,0);self.assertEqual(x.read_bytes(),y.read_bytes())
