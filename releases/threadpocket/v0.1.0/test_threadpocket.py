from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import unittest
from threadpocket import create

D=Path(__file__).parent


class Visitor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags=[];self.messages=[];self.current=None
    def handle_starttag(self,t,attrs):
        self.tags.append(t)
        if t=="p" and dict(attrs).get("class")=="message":
            self.current=""
    def handle_endtag(self,t):
        if t=="p" and self.current is not None:
            self.messages.append(self.current)
            self.current=None
    def handle_data(self,t):
        if self.current is not None:
            self.current+=t


class Tests(unittest.TestCase):
    def test_independent_html_roundtrip(self):
        r=(D/"example.json").read_bytes()
        p=Visitor()
        p.feed(create(r,"Title","html",["2"]))
        expected=json.loads(r)
        self.assertEqual(p.messages,[expected[i]["content"] for i in (0,1,4,5)])
        self.assertNotIn("img",p.tags)
        self.assertNotIn("script",p.tags)
    def test_escape_active_looking_text_and_title(self):
        b=json.dumps([{"role":"user","content":"<script>word</script>"},{"role":"assistant","content":"<img src=\"https://example.invalid\" onload=\"no\">"}]).encode()
        doc=create(b,"<iframe>","html")
        p=Visitor()
        p.feed(doc)
        self.assertEqual(p.messages,[x["content"] for x in json.loads(b)])
        self.assertFalse({"script","img","iframe"}&set(p.tags))
    def test_selection_preserves_exchange_number(self):
        r=create((D/"example.json").read_bytes(),"Title","text",["2","2-2"])
        self.assertIn("Exchange 3",r)
        self.assertNotIn("Private draft:",r)
        self.assertIn("2 exchanges included; 1 omitted.",r)
    def test_bad_transcripts(self):
        for b in (b"[]",b"{}",b'[{"role":"user","content":"one"}]',b'[{"role":"user","content":"a","content":"b"},{"role":"assistant","content":"c"}]'):
            with self.assertRaises(ValueError): create(b,"title","text")
    def test_bad_omit_or_title(self):
        b=(D/"example.json").read_bytes()
        for s in ("0", "2-1", "4", "1-3"):
            with self.assertRaises(ValueError): create(b,"title","text",[s])
        with self.assertRaises(ValueError): create(b,"bad\nline","text")
    def test_both_cli(self):
        args=[sys.executable,str(D/"threadpocket.py"),str(D/"example.json"),"--title","Exhibit reading copy","--omit","2"]
        for k,ext in [("html","html"),("text","txt")]:
            self.assertEqual(subprocess.check_output(args+["--format",k]),(D/f"EXPECTED.{ext}").read_bytes())

if __name__=="__main__":
    unittest.main()
