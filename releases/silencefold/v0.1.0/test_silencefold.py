from pathlib import Path
import unittest
from silencefold import fold,lookup,parse,wav

def noise(n):return b'\x00\x06'*n
def quiet(n):return bytes(2*n)
class Tests(unittest.TestCase):
    def test_known_gap(self):
        original=wav(noise(800)+quiet(8000)+noise(800),8000,1)
        out,d=fold(original)
        self.assertEqual(parse(out)[0],noise(800)+quiet(1280)+noise(800))
        self.assertEqual(d['removed'],[{'input_start':1440,'input_end':8160}])
        self.assertEqual(lookup(d,1440),8160)

    def test_short_quiet_kept(self):
        raw=wav(noise(640)+quiet(640)+noise(640),8000,1)
        out,d=fold(raw)
        self.assertEqual(out,raw)
        self.assertFalse(d['removed'])

    def test_stereo_activity_preserved(self):
        raw=wav((b'\0\0\x00\x06')*8000,8000,2)
        self.assertEqual(fold(raw)[0],raw)

    def test_invalid_policy_and_all_removed(self):
        raw=wav(quiet(8000),8000,1)
        with self.assertRaisesRegex(ValueError,'invalid quiet'):
            fold(raw,keep_ms=200)
        with self.assertRaisesRegex(ValueError,'remove every frame'):
            fold(raw,keep_ms=0)

    def test_alignment_and_unsupported_format(self):
        with self.assertRaisesRegex(ValueError,'align'):
            fold(wav(noise(8000),44100,1),block_ms=1)
        with self.assertRaisesRegex(ValueError,'sample rate'):
            fold(wav(noise(100),4000,1))

    def test_lookup_bad_output_and_map(self):
        out,d=fold(wav(noise(800)+quiet(8000)+noise(800),8000,1))
        with self.assertRaisesRegex(ValueError,'outside'):
            lookup(d,d['output_frames'])
        d['retained'][0]['output_end']+=1
        with self.assertRaisesRegex(ValueError,'length-preserving'):
            lookup(d,0)

    def test_corrupt_input(self):
        with self.assertRaises((EOFError,ValueError)):
            fold(b'bad')
