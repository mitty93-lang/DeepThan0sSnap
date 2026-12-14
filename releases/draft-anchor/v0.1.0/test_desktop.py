"""DraftAnchor unit checks and real browser/model qualification."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request

from draft_anchor import check

ROOT=Path(__file__).resolve().parent
TOOLS=["DRAFTANCHOR_LLAMA","DRAFTANCHOR_MODEL","DRAFTANCHOR_CHROME"]
READY=all(os.environ.get(k) for k in TOOLS)


class Inputs(unittest.TestCase):
    def test_accepts_only_selection_and_instruction(self):
        data={"selection":"Fixture prose.","instruction":"Fix spelling."}
        self.assertEqual(check(data),data)
        for bad in ({**data,"path":"/not/accepted"}, {**data,"selection":""}, {**data,"instruction":"x"*401},
                    {**data,"selection":"x"*2401},{**data,"selection":"a\x00b"}):
            with self.assertRaises(ValueError):
                check(bad)


@unittest.skipUnless(READY, "Pinned model, CPU runtime and headless browser are required for integration")
class DesktopFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cmd=[sys.executable,str(ROOT/"draft_anchor.py"),"--llama-server",os.environ[TOOLS[0]],"--model",os.environ[TOOLS[1]],"--port","0"]
        cls.proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        cls.addClassCleanup(cls.close)
        if not select.select([cls.proc.stdout],[],[],45)[0]:
            raise RuntimeError("DraftAnchor startup timeout")
        cls.url=cls.proc.stdout.readline().strip()
        if not cls.url.startswith("http://127.0.0.1:"):
            raise RuntimeError("DraftAnchor startup failed")
        cls.play=sync_playwright().start()
        cls.addClassCleanup(cls.play.stop)
        cls.browser=cls.play.chromium.launch(executable_path=os.environ[TOOLS[2]],headless=True,
                                       args=["--no-sandbox","--disable-dev-shm-usage"])
        cls.addClassCleanup(cls.browser.close)

    @classmethod
    def close(cls):
        if cls.proc.poll() is None:
            cls.proc.terminate()
            try:
                cls.proc.wait(10)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
                cls.proc.wait()
        cls.proc.stdout.close()
        cls.proc.stderr.close()

    def setUp(self):
        self.context=self.browser.new_context(accept_downloads=True,viewport={"width":1050,"height":800})
        self.addCleanup(self.context.close)
        self.page=self.context.new_page()
        self.page.goto(self.url)

    def fill(self,path,selection,direction):
        self.page.locator("#file").set_input_files(path)
        self.page.locator("#draft").wait_for(state="visible")
        self.page.wait_for_function("!document.getElementById('draft').disabled")
        self.page.locator("#source").evaluate("(el, value) => { const i=el.value.indexOf(value); if(i<0) throw Error('not found'); el.setSelectionRange(i,i+value.length); }",selection)
        self.page.locator("#instruction").fill(direction)
        self.page.locator("#draft").click()
        self.page.locator("#result").wait_for(state="visible",timeout=65_000)

    def test_model_edit_download_and_original_contents(self):
        with tempfile.TemporaryDirectory() as wd:
            p=Path(wd)/"notes.md"
            raw=b"\xef\xbb\xbfProgress notes\r\nThis is a smal notebook.\r\nLeave the footer alone.\r\n"
            p.write_bytes(raw)
            self.fill(p,"This is a smal notebook.","Correct the spelling of smal to small. Keep the sentence.")
            replacement=self.page.locator("#replacement").text_content()
            self.assertIn("small",replacement.lower())
            self.assertIn("notebook",replacement.lower())
            self.assertNotIn("smal notebook",replacement.lower())
            with self.page.expect_download() as info:
                self.page.locator("#save").click()
            download=info.value
            self.assertEqual(download.suggested_filename,"notes.edited.md")
            body=Path(download.path()).read_bytes()
            self.assertTrue(body.startswith(b"\xef\xbb\xbfProgress notes\r\n"))
            self.assertTrue(body.endswith(b"\r\nLeave the footer alone.\r\n"))
            self.assertIn(b"small",body.lower())
            self.assertEqual(p.read_bytes(),raw)

    def test_discard_prevents_export_and_replacement_is_text(self):
        with tempfile.TemporaryDirectory() as wd:
            p=Path(wd)/"example.txt"
            p.write_text("The ship has thre sails.")
            self.fill(p,"The ship has thre sails.","Correct thre to three. Keep the sentence.")
            self.assertIn("three",self.page.locator("#replacement").text_content().lower())
            self.assertEqual(self.page.locator("#replacement").locator("*").count(),0)
            self.page.locator("#discard").click()
            self.assertTrue(self.page.locator("#result").is_hidden())
            self.assertEqual(p.read_text(),"The ship has thre sails.")

    def test_wrong_origin_is_blocked(self):
        request=urllib.request.Request(self.url+"draft",data=b"{}",headers={"Origin":"https://outside.example.invalid","Content-Type":"application/json"})
        with self.assertRaises(urllib.error.HTTPError) as case:
            urllib.request.urlopen(request,timeout=5)
        self.assertEqual(case.exception.code,403)

    def test_browser_rejects_binary_and_does_not_enable_edit(self):
        self.page.locator("#file").set_input_files({"name":"bad.txt","mimeType":"text/plain","buffer":b"bad\x00text"})
        self.page.wait_for_function("document.getElementById('status').textContent.includes('nonempty')")
        self.assertTrue(self.page.locator("#draft").is_disabled())

if __name__=="__main__":
    unittest.main()
