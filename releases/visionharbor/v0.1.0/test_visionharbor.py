import hashlib,io,json,unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
import visionharbor as m
from score import grade
D=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
    def test_invalid_before_inference(self):
        with patch.object(m.backend,'request') as request:
            for b,pin in ((b'broken',digest(b'broken')),(b'changed','0'*64)):
                with self.assertRaises(ValueError):m.ask(1,'none',b,pin,'Which color?')
            request.assert_not_called()
    def test_exif_sent_upright(self):
        img=Image.new('RGB',(8,12),'blue');x=Image.Exif();x[274]=6
        b=io.BytesIO();img.save(b,format='JPEG',exif=x)
        with patch.object(m.backend,'request',return_value={'choices':[{'message':{'content':'Blue'},'finish_reason':'stop'}]}):
            actual=m.ask(1,'none',b.getvalue(),digest(b.getvalue()),'Which color?')
            self.assertEqual(actual['upright_dimensions'],[12,8])
            self.assertNotEqual(actual['image_sha256'],actual['upright_sha256'])
    def test_frozen_swaps(self):
        cases=json.loads((D/'cases/plan.json').read_bytes());self.assertEqual(len(cases),24)
        for a,b in zip(cases[::2],cases[1::2]):
            self.assertEqual(a['question'],b['question']);self.assertEqual(a['pair'],b['pair'])
            for row,c in ((a,(255,0,0)),(b,(0,0,255))):
                p=D/'cases'/row['file'];self.assertEqual(row['sha256'],digest(p.read_bytes()))
                with Image.open(p) as im:self.assertEqual(im.getpixel((112,110)),c)
    def test_no_partial_credit(self):
        self.assertFalse(grade(dict(answer='red and blue',expected='red',finish='stop')))
        self.assertFalse(grade(dict(answer='red',expected='red',finish='length')))
        self.assertTrue(grade(dict(answer='The color is red.',expected='red',finish='stop')))
