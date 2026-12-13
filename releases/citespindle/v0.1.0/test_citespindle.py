"""Parser, public REST and end-to-end citation verification."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import citespindle as c

HERE=Path(__file__).resolve().parent


class Research(unittest.TestCase):
    def test_exact_url_boundary(self):
        self.assertEqual(c.url_title("https://en.wikipedia.org/wiki/Greenwich%20Mean%20Time"),"Greenwich_Mean_Time")
        for u in ("https://en.wikipedia.org.evil.example/wiki/x","https://en.wikipedia.org@evil.example/wiki/x",
                  "http://en.wikipedia.org/wiki/Earth","https://en.wikipedia.org/wiki/Special%3ASearch",
                  "https://en.wikipedia.org/wiki/%2e%2e","https://en.wikipedia.org/wiki/Earth?q=x"):
            with self.subTest(u=u), self.assertRaises(ValueError):
                c.url_title(u)

    def test_parse_prose_and_links(self):
        p=c.Extract()
        p.feed('<html><head><title>ignored example</title></head><p>A representative paragraph with a <a href="./Scientist">chemist</a><sup>[1]</sup> and <a href="https://example.com">external text</a>.</p></html>')
        self.assertEqual(p.links,["Scientist"])
        self.assertNotIn("[1]",p.paragraphs[0]);self.assertIn("chemist",p.paragraphs[0])

    def test_drop_inset_and_table(self):
        p=c.Extract()
        p.feed('<table><tr><td><p>Do not capture this seemingly relevant entry.</p></td></tr></table><div class="hatnote"><p>Skip this alternate title with notes.</p></div><p>The usable introduction is retained as plain text.</p>')
        self.assertEqual(p.paragraphs,["The usable introduction is retained as plain text."])

    def test_bounds_and_types(self):
        for p in ({"queries":["a"]*4},{"queries":[]},{"queries":["x"],"max_pages":True},{"queries":["x"],"excerpt_chars":300},{"queries":["x"],"unexpected":"x"}):
            with self.subTest(p=p),self.assertRaises(ValueError):
                c.bounded_plan(p)

    def test_dedup_and_link_provenance(self):
        plan={"urls":["https://en.wikipedia.org/wiki/Greenwich_Mean_Time"],"queries":["GMT"],
              "follow_terms":["Royal Observatory"],"max_pages":2}
        rows=[({"revision":23},["Royal_Observatory,_Greenwich","Not_Followed"]),({"revision":24},["Another"])]
        with patch.object(c,"get_json",return_value={"pages":[{"key":"Greenwich_Mean_Time"}]}),patch.object(c,"read_article",side_effect=rows):
            report=c.research(plan)
        self.assertEqual([r["stage"] for r in report["sources"]],["direct_url","follow_up"])
        self.assertEqual(report["sources"][1]["from_revision"],23)
        self.assertEqual(report["pages_attempted"],2)

    def test_failure_is_reported_without_making_citation(self):
        with patch.object(c,"read_article",side_effect=[OSError("timeout"),({"revision":88},[])]):
            r=c.research({"urls":["https://en.wikipedia.org/wiki/Earth","https://en.wikipedia.org/wiki/Mars"]})
        self.assertEqual([x["revision"] for x in r["sources"]],[88])
        self.assertEqual(r["failures"],[{"stage":"direct_url","article":"Earth"}])

    def test_cli_invalid_plan(self):
        p=subprocess.run([sys.executable,str(HERE/"citespindle.py"),str(HERE/"absent.json")],capture_output=True)
        self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)

    def test_real_revision_search_and_second_hop(self):
        p=subprocess.run([sys.executable,str(HERE/"citespindle.py"),str(HERE/"plan.json")],
                         capture_output=True,text=True,timeout=70,check=True)
        out=json.loads(p.stdout)
        self.assertTrue(out["searches"][0]["matches"])
        a,b=out["sources"]
        self.assertEqual(a["key"],"Greenwich_Mean_Time")
        self.assertIn("Royal_Observatory",b["key"])
        self.assertEqual((b["stage"],b["from_revision"]),("follow_up",a["revision"]))
        for r in (a,b):
            self.assertTrue(r["revision_url"].endswith(str(r["revision"])))
            self.assertIn("creativecommons.org/licenses/by-sa/",r["license"])
            self.assertLessEqual(len(r["excerpt"]),131)
