import json,math,struct,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
R=Path(__file__).resolve().parent
F=R/'calibration.wav'
class Test(unittest.TestCase):
    def cli(self,*args,src=F):
        return subprocess.run([sys.executable,'-I',str(R/'voicemeter.py'),str(src),*args],capture_output=True,text=True)
    def test_exact_runs(self):
        r=self.cli();self.assertEqual(r.returncode,0)
        a,b=json.loads(r.stdout)['channels']
        self.assertEqual((a['saturation_samples'],b['saturation_samples']),(5,0))
        self.assertEqual([(m['start_frame'],m['end_frame_exclusive']) for m in a['first_runs']],[(1,3),(4,7)])
        self.assertEqual(a['first_runs'][1]['end_seconds'],.000875)
    def test_independent_level(self):
        a,b=json.loads(self.cli().stdout)['channels']
        self.assertEqual(a['peak_dbfs'],0)
        self.assertAlmostEqual(b['rms_dbfs'],20*math.log10(1/4),places=6)
    def test_gate(self):
        r=self.cli('--fail-on-saturation');self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout)['channels'][0]['qualifying_runs'],2)
    def test_width(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,1,8000,0,'NONE','not compressed'));w.writeframes(b'\x80')
            r=self.cli(src=p);self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_truncated(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav';p.write_bytes(F.read_bytes()[:-1])
            r=self.cli(src=p);self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_minimum(self):
        r=self.cli('--min-run','3');self.assertEqual(json.loads(r.stdout)['channels'][0]['qualifying_runs'],1)
    def test_chunk_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','not compressed'));w.writeframes(b'\0\0'*8191+struct.pack('<hhh',32767,32767,32767))
            r=self.cli(src=p);run=json.loads(r.stdout)['channels'][0]['first_runs'][0];self.assertEqual((run['start_frame'],run['end_frame_exclusive']),(8191,8194))
