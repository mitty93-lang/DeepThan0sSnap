import html
import json
from decimal import Decimal
from pathlib import Path
import subprocess
import sys
import unittest
from cueforge import render,timestamp,lines,layout,milliseconds


def report(rows):
    return {"words":[{"word":w,"start_seconds":Decimal(a),"end_seconds":Decimal(b)} for w,a,b in rows]}


class Tests(unittest.TestCase):
    def test_webvtt_sample(self):
        root=Path(__file__).parent
        r=subprocess.check_output([sys.executable,str(root/"cueforge.py"),str(root/"example.json")])
        self.assertEqual(r,(root/"EXPECTED.vtt").read_bytes())
        self.assertIn(b"00:00:02.500 --> 00:00:03.500",r)
        self.assertEqual(r.count(b" --> "),2)
    def test_layout_independent_partition(self):
        rows=[(f"t{i}",250*i,250*i+250) for i in range(5)]
        width=7
        got=list(layout(rows,width,5500,750))
        # Exhaust possible breakpoint sets; all five words require at least two cues.
        feasible=[]
        for mask in range(1<<(len(rows)-1)):
            group=[]
            sizes=[]
            for j,(t,_,_) in enumerate(rows):
                group.append(t)
                if j==len(rows)-1 or (mask>>j)&1:
                    sizes.append(len(group))
                    group=[]
            if max(sizes)<=4:
                feasible.append(len(sizes))
        self.assertEqual(len(got),min(feasible))
        self.assertEqual([t for _,_,v in got for line in v for t in line.split()],[t for t,_,_ in rows])
        self.assertTrue(all(len(s)<=width for _,_,v in got for s in v))
    def test_empty_and_markup(self):
        self.assertEqual(render({"words":[]}),("WEBVTT\n\n",[]))
        out,_=render(report([("<test>&",0,1),("a-->b",1,2)]))
        self.assertIn("&lt;test&gt;&amp; a--&gt;b",out)
        self.assertEqual(html.unescape(out.splitlines()[4]),"<test>& a-->b")
    def test_overlong_word_preserved(self):
        s,w=render(report([("abcdefghijkl",0,10),("yes",10,11)]),width=8)
        self.assertEqual(w,[1])
        self.assertIn("abcdefghijkl",s)
    def test_bad_timing_and_text(self):
        for seq in [[("a",0,0)],[("a",0,2),("b",1,3)],[("a\nb",0,1)],[("x",-1,3)]]:
            with self.assertRaises(ValueError):
                render(report(seq))
    def test_exact_rounding_and_hour(self):
        self.assertEqual(milliseconds(Decimal("0.0005")),1)
        self.assertEqual(timestamp(3661123),"01:01:01.123")
        self.assertEqual(lines(["one","two","three","four"],10),["one two","three four"])


if __name__=="__main__":
    unittest.main()
