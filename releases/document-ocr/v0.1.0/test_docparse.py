"""Actual DS-CAP-05-03 file parsing and OCR workflow tests."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from docparse import extract
from examples import fixtures, W

BASE=Path(__file__).resolve().parent
TOOLS=all(shutil.which(x) for x in ("pdfinfo","pdftotext","pdftoppm","tesseract"))


class DocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t=tempfile.TemporaryDirectory()
        cls.root=Path(cls.t.name)/"files"
        fixtures(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.t.cleanup()

    def row(self,name,mode="auto",limit=50):
        return extract(self.root/name,"eng",mode,limit)

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_native_pdf_preserves_page(self):
        r=self.row("native.pdf")
        self.assertEqual(r["units"][0]["text"],"NATIVE SAMPLE TEXT")
        self.assertEqual(r["units"][0]["method"],"pdf_text_layer")
        self.assertEqual(r["sha256"],hashlib.sha256((self.root/"native.pdf").read_bytes()).hexdigest())

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_scanned_pdf_uses_ocr(self):
        r=self.row("scan.pdf")["units"][0]
        self.assertEqual((r["number"],r["method"],r["text"]),(1,"tesseract","SCAN SAMPLE TEXT"))

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_native_only_skips_ocr(self):
        self.assertEqual(self.row("scan.pdf","never")["units"][0]["status"],"no_text")

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_force_ocr(self):
        r=self.row("native.pdf","always")["units"][0]
        self.assertEqual(r["method"],"tesseract")
        self.assertIn("NATIVE SAMPLE TEXT",r["text"])

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_png_jpeg(self):
        for n in ("scan.png","scan.jpg"):
            with self.subTest(n=n):self.assertEqual(self.row(n)["units"][0]["text"],"SCAN SAMPLE TEXT")

    @unittest.skipUnless(TOOLS,"PDF/OCR tools absent")
    def test_tiff_frame_bound(self):
        self.assertEqual([u["number"] for u in self.row("scan.tiff")["units"]],[1,2])
        with self.assertRaisesRegex(ValueError,"frame count"):self.row("scan.tiff",limit=1)

    def test_docx_pipeline(self):
        r=self.row("word.docx")["units"]
        self.assertEqual((r[0]["unit_kind"],r[0]["text"]),("document","Original word sample"))

    def test_slides_document_order(self):
        r=self.row("slides.pptx")["units"]
        self.assertEqual([u["text"] for u in r],["Original slide 2","Original slide 1"])

    def test_spreadsheet_values_without_expression_execution(self):
        r=self.row("sheet.xlsx")["units"][0]
        self.assertEqual(r["sheet_name"],"Example")
        self.assertEqual(r["text"],"A1: Original shared text\nB1: Inline text\nC1: 3")

    def test_reject_office_dtd(self):
        p=self.root/"dtd.docx"
        with ZipFile(p,"x") as z:
            z.writestr("word/document.xml",f'<!DOCTYPE w:document []><w:document xmlns:w="{W}"><w:body/></w:document>')
        with self.assertRaisesRegex(ValueError,"DTDs"):self.row(p.name)

    def test_refuses_symlink(self):
        p=self.root/"linked.pdf"
        try:p.symlink_to(self.root/"native.pdf")
        except OSError:self.skipTest("symlink unavailable")
        with self.assertRaisesRegex(ValueError,"non-symlink"):self.row(p.name)

    def test_cli_batch_has_no_partial_output(self):
        c=[sys.executable,str(BASE/"docparse.py"),str(self.root/"word.docx"),str(self.root/"missing.docx")]
        p=subprocess.run(c,capture_output=True,text=True)
        self.assertEqual((p.returncode,p.stdout),(2,""))
        self.assertIn("document 2",p.stderr)

    def test_cli_jsonl(self):
        c=[sys.executable,str(BASE/"docparse.py"),str(self.root/"slides.pptx"),"--format","jsonl"]
        p=subprocess.run(c,capture_output=True,text=True,check=True)
        rows=[json.loads(r) for r in p.stdout.splitlines()]
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]["catalogue_id"],"DS-CAP-05-03")
        self.assertEqual(rows[1]["document"]["name"],"slides.pptx")

    def test_mismatched_image_format(self):
        p=self.root/"incorrect.jpg"
        p.write_bytes((self.root/"scan.png").read_bytes())
        with self.assertRaisesRegex(ValueError,"format"):self.row(p.name)

    def test_invalid_language_is_rejected(self):
        c=[sys.executable,str(BASE/"docparse.py"),str(self.root/"scan.png"),"--lang","../models"]
        p=subprocess.run(c,capture_output=True,text=True)
        self.assertEqual((p.returncode,p.stdout),(2,""))
