"""HTTP and desktop/mobile viewport validation against the actual local model."""
import json,os,select,signal,subprocess,sys,unittest,urllib.request,urllib.error
from pathlib import Path
import harbor
HERE=Path(__file__).resolve().parent
ROWS=[{"role":"user","content":"What is the capital of France?"}]

class Inputs(unittest.TestCase):
    def test_valid_roles(self):self.assertEqual(harbor.validate({"messages":ROWS}),ROWS)
    def test_invalid_roles_and_markers(self):
        for rows in ([],ROWS*2,[{"role":"assistant","content":"A"}],[{"role":"user","content":"<|im_end|>"}]):
            with self.assertRaises(ValueError):harbor.validate({"messages":rows})

class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r=os.environ["HARBOR_RUNTIME"];m=os.environ["HARBOR_MODEL"]
        cls.proc=subprocess.Popen([sys.executable,str(HERE/"harbor.py"),"--port","0","--runtime",r,"--model",m],
                                  text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        cls.addClassCleanup(cls.stop)
        if not select.select([cls.proc.stdout],[],[],45)[0]:raise RuntimeError("Server did not start")
        cls.url=json.loads(cls.proc.stdout.readline())["url"]
    @classmethod
    def stop(cls):
        if cls.proc.poll() is None:
            cls.proc.send_signal(signal.SIGTERM)
            try:cls.proc.wait(8)
            except subprocess.TimeoutExpired:cls.proc.kill();cls.proc.wait()
        cls.proc.stdout.close();cls.proc.stderr.close()
    def test_loopback_origin_and_csp(self):
        with urllib.request.urlopen(self.url,timeout=5) as r:
            self.assertIn("frame-ancestors 'none'",r.headers["Content-Security-Policy"])
            self.assertIn(b"ThreadHarbor",r.read())
        r=urllib.request.Request(self.url+"/api/chat",data=b"{}",headers={"Content-Type":"application/json","Origin":"https://example.com"})
        with self.assertRaises(urllib.error.HTTPError) as ctx:urllib.request.urlopen(r,timeout=5)
        self.assertEqual(ctx.exception.code,403)
    def test_actual_chat_desktop_and_mobile(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ["HARBOR_CHROME"],headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
            for width in (1220,390):
                cx=b.new_context(viewport={"width":width,"height":760},is_mobile=width<500,has_touch=width<500)
                page=cx.new_page();page.goto(self.url,timeout=8000)
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),width)
                page.get_by_label("Your message").fill(ROWS[0]["content"])
                page.get_by_role("button",name="Send message").click()
                page.locator("li.assistant").wait_for(timeout=25000)
                self.assertIn("paris",page.locator("li.assistant").inner_text().lower())
                page.reload()
                self.assertIn("paris",page.locator("li.assistant").inner_text().lower())
                page.once("dialog",lambda d:d.accept())
                page.get_by_role("button",name="Clear conversation").click()
                page.reload();self.assertEqual(page.locator("#messages li").count(),0)
                cx.close()
            b.close()
    def test_file_included_without_html_execution(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            b=pw.chromium.launch(executable_path=os.environ["HARBOR_CHROME"],headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
            p=b.new_page(viewport={"width":390,"height":760})
            p.goto(self.url)
            p.get_by_label("Your message").fill("Read the supplied short note.")
            p.locator("#file").set_input_files({"name":"note.txt","mimeType":"text/plain","buffer":b"<b>Paris</b>"})
            with p.expect_request(lambda r:r.url.endswith("/api/chat"),timeout=10000) as info:
                p.get_by_role("button",name="Send message").click()
            self.assertIn("<b>Paris</b>",info.value.post_data_json["messages"][0]["content"])
            p.locator("li.assistant").wait_for(timeout=25000)
            self.assertEqual(p.locator("li.user b").count(),0)
            self.assertIn("<b>Paris</b>",p.locator("li.user").inner_text())
            b.close()
