import csv
import io
import json
import os
import subprocess
import sys
from urllib.error import URLError
from urllib.parse import parse_qs,urlsplit
import unittest
import source_sift as s


def record(*,license="https://creativecommons.org/licenses/by/4.0/",artist="Tester",asset="https://upload.wikimedia.org/a.jpg",mime="image/jpeg"):
    return {"index":1,"title":"File:Sample.jpg","imageinfo":[
        {"url":asset,"mime":mime,"descriptionurl":"https://commons.wikimedia.org/wiki/File:Sample.jpg",
         "extmetadata":{"Artist":{"value":artist},"LicenseUrl":{"value":license},"LicenseShortName":{"value":"Example"}}}]}


class SearchTests(unittest.TestCase):
    def test_html_and_entity_cleaning(self):
        text="Hello <script>not content</script> <span>plain &amp; simple</span>"
        self.assertEqual(s.clean(text),"Hello plain & simple")

    def test_web_title_link_and_deduplication(self):
        a={"key":"2 + 3","title":"2 + 3","description":"Arithmetic"}
        p=s.web({"pages":[a,a]})
        self.assertEqual(len(p),1)
        self.assertTrue(p[0]["url"].endswith("2%20%2B%203"))

    def test_open_license_metadata_and_tracking_cleaning(self):
        i=record(artist="<b>Open Artist</b>",asset="https://upload.wikimedia.org/a.jpg?utm_source=commons")
        d=s.images({"query":{"pages":{"1":i}}})
        self.assertEqual((d[0]["attribution"],d[0]["asset_url"]),("Open Artist","https://upload.wikimedia.org/a.jpg"))

    def test_image_requires_author_for_licensed_items(self):
        self.assertFalse(s.images({"query":{"pages":{"1":record(artist="")}}}))

    def test_image_excludes_disallowed_media_and_license(self):
        for x in (record(mime="image/svg+xml"),record(license="https://creativecommons.org/licenses/by-nc/4.0/"),
                  record(asset="https://upload.wikimedia.org.evil.example/x.jpg")):
            with self.subTest(x=x):self.assertFalse(s.images({"query":{"pages":{"1":x}}}))

    def test_cc0_without_creator(self):
        a=record(license="https://creativecommons.org/publicdomain/zero/1.0/",artist="")
        self.assertEqual(len(s.images({"query":{"pages":{"1":a}}})),1)

    def test_endpoint_fixed_query_encoded(self):
        seen=[]
        def fake(url):
            seen.append(url)
            return {"pages":[]} if "w/rest.php" in url else {"batchcomplete":""}
        s.plan("fern & moss",3,"both",fake)
        self.assertEqual([urlsplit(x).hostname for x in seen],["en.wikipedia.org","commons.wikimedia.org"])
        self.assertEqual(parse_qs(urlsplit(seen[0]).query)["q"],["fern & moss"])

    def test_unavailable_preserves_other_results(self):
        def fetch(url):
            if "commons" in url:raise URLError("sample error")
            return {"pages":[{"key":"Fern","title":"Fern"}]}
        r=s.plan("fern",3,"both",fetch)
        self.assertEqual(r["surfaces"]["image"]["status"],"unavailable")
        self.assertEqual(r["results"][0]["title"],"Fern")

    def test_rejected_input(self):
        for q in ("x","\naaa","x"*161):
            with self.subTest(q=q),self.assertRaises(ValueError):
                s.plan(q,4,"both",lambda _:None)

    def test_csv_export_not_formula(self):
        r=s.dump_csv({"results":[{"title":" =1+1"}]})
        self.assertEqual(next(csv.DictReader(io.StringIO(r)))["title"],"' =1+1")

    @unittest.skipUnless(os.getenv("SOURCESIFT_LIVE"),"set SOURCESIFT_LIVE=1 to exercise both official endpoints")
    def test_live_cli_both_searches(self):
        r=json.loads(subprocess.check_output([sys.executable,"source_sift.py","red panda","--limit","3"],timeout=25))
        self.assertEqual({row["kind"] for row in r["results"]},{"web","image"})
        self.assertTrue(all(row["status"]=="ok" for row in r["surfaces"].values()))
        self.assertTrue(any(row["url"].endswith("/Red_panda") for row in r["results"]))
        for i in (x for x in r["results"] if x["kind"]=="image"):
            self.assertTrue(s.cc_url(i["license_url"]))
