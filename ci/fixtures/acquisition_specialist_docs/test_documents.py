"""Trusted generated input tests for distinct local document engines."""
import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

class Documents(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("scripts.acquisition_specialist_docs"),"specialist document adapter missing")
        from scripts import acquisition_specialist_docs
        self.a=acquisition_specialist_docs
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.html=b"<!doctype html><html><body><h1>ZEIBAEL DOCUMENT</h1><table><tr><th>Item</th><th>Value</th></tr><tr><td>Sample</td><td>12345</td></tr></table></body></html>"
        self.csv=b"item,value\nSample,12345\n"

    def test_html_and_csv_markitdown(self):
        for kind,data in [("html",self.html),("csv",self.csv)]:
            r=self.a.extract(data,kind,"markitdown")
            self.assertIn("12345",r["text"])
            self.assertIn("Sample",r["text"])
            self.assertEqual(r["sha256"],hashlib.sha256(data).hexdigest())

    def test_docling_docx(self):
        from docx import Document
        import io
        d=Document()
        d.add_heading("ZEIBAEL DOCUMENT",level=1)
        table=d.add_table(rows=2,cols=2)
        for cell,value in zip([c for row in table.rows for c in row.cells],["Item","Value","Sample","12345"]):cell.text=value
        out=io.BytesIO();d.save(out)
        r=self.a.extract(out.getvalue(),"docx","docling")
        self.assertIn("ZEIBAEL DOCUMENT",r["text"])
        self.assertIn("12345",r["text"])
        self.assertIn("Sample",r["text"])

    def test_tika_html(self):
        import os
        r=self.a.extract(self.html,"html","tika",tika_jar=os.environ["TIKA_JAR"])
        self.assertIn("ZEIBAEL DOCUMENT",r["text"])
        self.assertIn("12345",r["text"])

    def test_guard_rejects_unknown_inputs(self):
        for raw,kind,engine in [(b"x"*8000001,"html","markitdown"),(b"test","exe","markitdown"),(b"test","html","cloud"),(b"not zip","docx","docling")]:
            with self.subTest(kind=kind,engine=engine),self.assertRaises(ValueError):
                self.a.extract(raw,kind,engine)
if __name__=="__main__":unittest.main()
