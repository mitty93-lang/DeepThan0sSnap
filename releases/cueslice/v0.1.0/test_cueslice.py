import io
import unittest
import wave
from cueslice import slice_pair, parse, format_time
def assets():
    w=io.BytesIO()
    with wave.open(w,"wb") as a:
        a.setparams((1,2,8000,0,"NONE","not compressed"))
        a.writeframes(bytes(range(256))*125)
    return w.getvalue(),b"WEBVTT\n\n00:00:00.100 --> 00:00:00.700\nA\n\n00:00:01.000 --> 00:00:01.900\nB\n"

class Slice(unittest.TestCase):
    def test_exact_frame_slice(self):
        w,v=assets()
        result,_,r=slice_pair(w,v,500,1500)
        self.assertEqual(r["frames"],8000)
        with wave.open(io.BytesIO(w)) as inp, wave.open(io.BytesIO(result)) as out:
            inp.setpos(4000)
            self.assertEqual(inp.readframes(8000),out.readframes(8000))
    def test_cue_clipping(self):
        w,v=assets()
        _,out,_=slice_pair(w,v,500,1500)
        self.assertIn(b"00:00:00.000 --> 00:00:00.200\nA",out)
        self.assertIn(b"00:00:00.500 --> 00:00:01.000\nB",out)
    def test_outside_audio(self):
        with self.assertRaises(ValueError): slice_pair(*assets(),0,2100)
    def test_bad_cue(self):
        w,v=assets()
        with self.assertRaises(ValueError): slice_pair(w,v.replace(b"01.900",b"02.900"),0,1000)
    def test_overlap(self):
        w,v=assets()
        with self.assertRaises(ValueError): slice_pair(w,v.replace(b"01.000",b"00.600"),0,1000)
    def test_empty_excerpt_cues(self):
        w,v=assets()
        self.assertEqual(slice_pair(w,v,700,1000)[2]["cues"],0)
    def test_roundtrip_time(self):
        self.assertEqual(parse(format_time(10000001)),10000001)
