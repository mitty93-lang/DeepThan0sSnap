import copy,io,json,tempfile,subprocess,sys,zipfile
from html.parser import HTMLParser
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from studio import inspect,bundle,enc,sha,SCHEMA,render
VTT=Path("EXAMPLE.vtt").read_bytes();PLAN=Path("EXAMPLE.json").read_bytes()
def call(a):return subprocess.run([sys.executable,"-B","studio.py",*a],capture_output=True)
class Links(HTMLParser):
 def __init__(self):super().__init__();self.ids=[];self.href=[];self.tags=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs);self.tags.append(tag)
  if "id"in d:self.ids.append(d["id"])
  if "href"in d:self.href.append(d["href"])
class ChapterTests(TestCase):
 def test_source_example(self):
  r=inspect(VTT,PLAN);self.assertEqual(enc(r),Path("EXAMPLE-REPORT.json").read_bytes())
  self.assertEqual(r["source_cues"],5);self.assertEqual(r["selected_cues"],4);self.assertEqual(r["omitted_cues"],[3])
  self.assertEqual(r["chapters"][0]["cues"][1]["lines"],["The first card is <blue>.","Fold the paper."])
  self.assertEqual(bundle(VTT,PLAN,r["review_pin"]),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(VTT,PLAN,r["review_pin"])))as z:
   self.assertEqual(set(z.namelist()),{"plan.json","chapter-map.json","reading.html","transcript.txt","receipt.json","SHA256SUMS"})
   for k in z.namelist():self.assertNotIn(b"Omitted fictional aside",z.read(k))
   page=z.read("reading.html").decode();self.assertIn("&lt;blue&gt;",page)
   self.assertNotIn("<blue>",page);parser=Links();parser.feed(page)
   self.assertTrue(set(parser.href)<=set("#"+i for i in parser.ids));self.assertEqual(len(parser.ids),len(set(parser.ids)));self.assertNotIn("script",parser.tags)
 def test_partition_reference(self):
  n=0
  for marks in product(range(3),repeat=5):
   groups=[];omits=[]
   for i,m in enumerate(marks,1):
    if m==0:omits.append(i)
    elif m==1:groups.append([i])
    elif groups and i-1 in groups[-1]:groups[-1].append(i)
    else:break
   else:
    if not groups:continue
    x=json.loads(PLAN);x["chapters"]=[dict(id="c"+str(k),title="Section "+str(k),first=g[0],last=g[-1])for k,g in enumerate(groups,1)];x["omitted"]=omits
    r=inspect(VTT,enc(x));self.assertEqual([[int(c["id"][4:])for c in g["cues"]]for g in r["chapters"]],groups);self.assertEqual(r["omitted_cues"],omits)
    self.assertEqual(r["selected_cues"]+len(omits),5);n+=1
  self.assertEqual(n,88)
 def test_exact_timing(self):
  r=inspect(VTT,PLAN);self.assertEqual([(c["start_ms"],c["end_ms"])for s in r["chapters"]for c in s["cues"]],[(0,2000),(2500,4000),(7000,9000),(9500,11000)])
  v=b"\xef\xbb\xbf"+VTT.replace(b"\n",b"\r\n");x=json.loads(PLAN);x["source_sha256"]=sha(v);self.assertEqual(inspect(v,enc(x))["chapters"],r["chapters"])
 def test_bad_input(self):
  for fn in (lambda x:x.update(source_sha256="0"*64),lambda x:x.update(omitted=[]),lambda x:x.update(omitted=[3,3]),lambda x:x["chapters"][1].update(first=2),lambda x:x["chapters"][0].update(first=True),lambda x:x["chapters"][0].update(title="\n")):
   x=json.loads(PLAN);fn(x)
   with self.assertRaises(ValueError):inspect(VTT,enc(x))
  for v in (VTT.replace(b"00:00:02.500",b"00:00:01.500"),VTT.replace(b"&lt;blue&gt;",b"<blue>"),VTT.replace(b"00:00:02.500",b"00:00:72.500")):
   x=json.loads(PLAN);x["source_sha256"]=sha(v)
   with self.assertRaises(ValueError):inspect(v,enc(x))
  with self.assertRaises(ValueError):inspect(VTT,b'{"schema":1,"schema":2}')
 def test_cli(self):
  r=inspect(VTT,PLAN);pin=r["review_pin"]
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"x.zip";self.assertEqual(call(["inspect","EXAMPLE.vtt","EXAMPLE.json"]).stdout,enc(r));self.assertEqual(call(["export","EXAMPLE.vtt","EXAMPLE.json","0"*64,str(p)]).returncode,2);self.assertFalse(p.exists())
   self.assertEqual(call(["export","EXAMPLE.vtt","EXAMPLE.json",pin,str(p)]).returncode,0);self.assertEqual(call(["verify","EXAMPLE.vtt","EXAMPLE.json",pin,str(p)]).returncode,0)
   self.assertEqual(call(["export","EXAMPLE.vtt","EXAMPLE.json",pin,str(p)]).returncode,2)
   x=json.loads(PLAN);x["title"]="Different";new=Path(t)/"new.json";new.write_bytes(enc(x))
   self.assertEqual(call(["verify","EXAMPLE.vtt",str(new),pin,str(p)]).returncode,2)
   p.write_bytes(p.read_bytes()+b"x");self.assertEqual(call(["verify","EXAMPLE.vtt","EXAMPLE.json",pin,str(p)]).returncode,2)
   with mock.patch("studio.LIMIT",16):
    with self.assertRaises(ValueError):bundle(VTT,PLAN,pin)
