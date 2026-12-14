import io,json,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
from captionassembly import build
def make_wave(path,n,rate=16000):
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(b"\0\x10"*n)
class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup); self.p=Path(self.tmp.name)
        self.m=self.p/"join.json"
        self.m.write_text('{"gap_ms":800,"segments":[{"id":"a","wav":"a.wav","transcript":"a.json"},{"id":"b","wav":"b.wav","transcript":"b.json"}]}')
        for n,word in (("a","First."),("b","Second.")):
            make_wave(self.p/f"{n}.wav",16000)
            (self.p/f"{n}.json").write_text(json.dumps({"words":[{"word":word,"start_seconds":0,"end_seconds":0.5}]}))
    def test_exact_frames_and_timing(self):
        wav,vtt,r=build(self.m)
        self.assertEqual(r["segments"][1]["first_frame"],28800)
        self.assertIn(b"00:00:01.800 --> 00:00:02.300",vtt)
        with wave.open(io.BytesIO(wav),"rb") as f:self.assertEqual(f.getnframes(),44800)
    def test_mix_rates(self):
        make_wave(self.p/"b.wav",22050,22050)
        with self.assertRaises(ValueError):build(self.m)
    def test_clip_or_hash_mismatch(self):
        f=self.p/"b.json";f.write_text('{"words":[{"word":"bad","start_seconds":0,"end_seconds":1.01}]}')
        with self.assertRaises(ValueError):build(self.m)
        for field in ("sha256","input_sha256"):
            f.write_text(json.dumps({field:"wrong","words":[]}))
            with self.assertRaises(ValueError):build(self.m)
    def test_truncated_audio(self):
        f=self.p/"b.wav";f.write_bytes(f.read_bytes()[:-4])
        with self.assertRaises(ValueError):build(self.m)
    def test_csv_not_used_atomic_cli(self):
        p=self.p/"delivery";args=[sys.executable,"captionassembly.py",str(self.m),str(p)]
        r=subprocess.run(args,check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(r.stdout)["words"],2)
        original=(p/"assembled.wav").read_bytes()
        self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)
        self.assertEqual((p/"assembled.wav").read_bytes(),original)
    def test_escape(self):
        (self.p/"a.json").write_text('{"words":[{"word":"<&>","start_seconds":0,"end_seconds":0.5}]}')
        self.assertIn(b"&lt;&amp;&gt;",build(self.m)[1])
