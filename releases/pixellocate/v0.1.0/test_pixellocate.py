import json
from pathlib import Path
import unittest
from pixellocate import annotate,box,plain_json
R=Path(__file__).resolve().parent
def raw(f):return (R/f).read_bytes()
args=(raw('sheet.png'),raw('layout.json'),raw('answers.json'),[raw('wide.png'),raw('tall.png')])
class Tests(unittest.TestCase):
    def test_exact_resolution(self):
        result,crops=annotate(*args)
        self.assertEqual([r['source_rect'] for r in result['crops']],[[34,13,181,88],[5,29,35,85]])
        self.assertEqual(set(crops),{'wide-region.png','tall-region.png'})
    def test_padding_fails(self):
        with self.assertRaisesRegex(ValueError,'padding'):
            annotate(*args[:2],raw('padding.json'),args[3])
    def test_layout_integrity(self):
        with self.assertRaisesRegex(ValueError,'pins'):
            annotate(args[0],args[1]+b'\n',*args[2:])
    def test_source_integrity(self):
        with self.assertRaisesRegex(ValueError,'original panel'):
            annotate(*args[:3],args[3][::-1])
    def test_coordinates_checked(self):
        with self.assertRaises(ValueError):box([10,10,8,12],(20,20))
        with self.assertRaises(ValueError):box([True,1,2,3],(20,20))
    def test_duplicate_json_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):
            plain_json(b'{"box":0,"box":1}')
    def test_cross_panel_refused(self):
        d=json.loads(args[2]);d['boxes'][0]['edges_ppm']=[100000,450000,750000,650000]
        with self.assertRaisesRegex(ValueError,'multiple images'):
            annotate(*args[:2],json.dumps(d).encode(),args[3])
