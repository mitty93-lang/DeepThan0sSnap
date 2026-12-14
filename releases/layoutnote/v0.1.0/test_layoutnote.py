from decimal import Decimal
from pathlib import Path
import subprocess,sys,unittest
from layoutnote import scan
R=Path(__file__).resolve().parent
T=(R/'demo/native.tsv').read_bytes()
class Tests(unittest.TestCase):
 def test_engine_fixture(self):
  r=scan(T,Decimal(80))
  self.assertEqual((r['pages'],r['words']),(1,4))
  self.assertEqual([l['text'] for l in r['lines']],['LIBRARY ACCESS','MONDAY MORNING'])
 def test_threshold_counts_recompute(self):
  a=scan(T,Decimal(100))
  words=[w for line in a['lines'] for w in line['words']]
  self.assertEqual(a['review_words'],sum(Decimal(w['confidence'])<100 for w in words))
  self.assertTrue(a['review_words']>0)
 def test_boundaries_and_duplicates(self):
  line=T.splitlines()[-1].split(b'\t');line[6]=b'9000'
  with self.assertRaisesRegex(ValueError,'outside page'):scan(b'\n'.join(T.splitlines()[:-1]+[b'\t'.join(line)]),Decimal(80))
  with self.assertRaisesRegex(ValueError,'repeated'):scan(T+T.splitlines()[-1]+b'\n',Decimal(80))
 def test_header_confidence_and_bom(self):
  self.assertEqual(scan(b'\xef\xbb\xbf'+T,Decimal(80))['words'],4)
  line=T.splitlines()[-1].split(b'\t');line[10]=b'101'
  with self.assertRaisesRegex(ValueError,'bounds'):scan(b'\n'.join(T.splitlines()[:-1]+[b'\t'.join(line)]),Decimal(80))
  with self.assertRaises(ValueError):scan(b'no header\n',Decimal(80))
 def test_line_extent(self):
  for r in scan(T,Decimal(80))['lines']:
   a,b,c,d=r['box']
   for w in r['words']:
    x,y,ww,hh=w['box'];self.assertTrue(a<=x and b<=y and x+ww<=a+c and y+hh<=b+d)
 def test_cli(self):
  c=[sys.executable,str(R/'layoutnote.py')]
  a=subprocess.run(c+[str(R/'demo/native.tsv')],check=True,capture_output=True);self.assertEqual(a.stdout,(R/'EXPECTED.json').read_bytes())
  a=subprocess.run(c+[str(R/'missing.tsv')],capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
