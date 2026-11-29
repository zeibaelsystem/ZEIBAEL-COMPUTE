"""Functional contracts for archive handling, WARC capture and local data extraction."""
import io
import json
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

class Extended(unittest.TestCase):
    def setUp(self):
        from scripts import acquisition_extended as e
        self.e=e

    def test_tar_zip_contents_without_unpacking(self):
        import base64
        for kind in ("zip","tar","tar.gz"):
            out=io.BytesIO()
            if kind=="zip":
                with zipfile.ZipFile(out,"w") as z:z.writestr("folder/a.txt","ZEIBAEL")
            else:
                with tarfile.open(fileobj=out,mode="w:gz" if kind=="tar.gz" else "w") as t:
                    member=tarfile.TarInfo("folder/a.txt")
                    member.size=7
                    t.addfile(member,io.BytesIO(b"ZEIBAEL"))
            r=self.e.archive_contents(out.getvalue(),kind)
            self.assertEqual(base64.b64decode(r[0]["base64"]),b"ZEIBAEL")
            self.assertEqual(r[0]["name"],"folder/a.txt")
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode="w") as t:
            member=tarfile.TarInfo("../escape")
            member.size=1;t.addfile(member,io.BytesIO(b"x"))
        with self.assertRaises(ValueError):self.e.archive_contents(out.getvalue(),"tar")

    def test_archive_symlink(self):
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode="w") as t:
            member=tarfile.TarInfo("link");member.type=tarfile.SYMTYPE;member.linkname="/outside"
            t.addfile(member)
        with self.assertRaises(ValueError):self.e.archive_contents(out.getvalue(),"tar")

    def test_capture_preserves_scope_and_stop(self):
        from scripts.acquisition_core import Response
        from scripts.acquisition_data_formats import read_warc
        calls=[]
        def fetch(url,limit):
            calls.append(url)
            if url.endswith("/robots.txt"):
                return Response(200,"text/plain",b"User-agent: *\nDisallow: /blocked\n")
            return Response(200,"text/html",b'<h1>ZEIBAEL</h1><a href="/blocked">X</a>')
        raw,report=self.e.capture_web(["https://example.org/"],{"example.org"},
                                      fetch=fetch,sleep=lambda _:None)
        self.assertEqual(calls,["https://example.org/robots.txt","https://example.org/"])
        r=read_warc(raw)
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]["extraction"]["text"],"ZEIBAEL X")
        self.assertEqual(report["captured"],1)
        self.assertEqual(report["records"][1]["status"],"denied")

    def test_pdf_table_and_layout(self):
        import fitz
        with fitz.open() as d:
            p=d.new_page()
            for x in (50,150,250):p.draw_line((x,50),(x,110))
            for y in (50,80,110):p.draw_line((50,y),(250,y))
            for x,y,text in [(65,70,"Item"),(165,70,"Value"),(65,100,"Sample"),(165,100,"42")]:
                p.insert_text((x,y),text)
            raw=d.tobytes()
        result=self.e.pdf_layout(raw)
        self.assertEqual(result[0]["tables"][0],[["Item","Value"],["Sample","42"]])
        self.assertTrue(any(w["text"]=="Sample" for w in result[0]["words"]))

    def test_index_filter(self):
        import polars as pl
        out=io.BytesIO()
        pl.DataFrame({"url_host_name":["example.org","other.org","example.org"],
                      "url":["https://example.org/a","https://other.org/a","https://example.org/b"],
                      "fetch_status":[200,200,404],
                      "warc_filename":["a","b","c"],"warc_record_offset":[10,20,30],
                      "warc_record_length":[5,6,7]}).write_parquet(out)
        r=self.e.query_local_index(out.getvalue(),"example.org",limit=5)
        self.assertEqual(len(r),1)
        self.assertEqual(r[0]["url"],"https://example.org/a")

if __name__=="__main__":unittest.main(verbosity=2)
