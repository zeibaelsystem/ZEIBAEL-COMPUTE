"""Fail-closed robots and persistent storage limits; injected fixture transport only."""
import tempfile
import unittest
from pathlib import Path
from scripts.acquisition_core import Response,crawl
from scripts.acquisition_frontier import Frontier

class SafetyBudget(unittest.TestCase):
    def test_wildcard_and_end_anchor_denial(self):
        seen=[]
        def fetch(url,limit):
            seen.append(url)
            if url.endswith("/robots.txt"):
                return Response(200,"text/plain",b"User-agent: *\nDisallow: /*.pdf$\n")
            return Response(200,"text/plain",b"ok")
        report=crawl(["https://example.org/report.pdf"],{"example.org"},fetch,sleep=lambda _:None)
        self.assertEqual(seen,["https://example.org/robots.txt"])
        self.assertIn(report["records"][0]["status"],{"denied","robots_unavailable"})

    def test_ambiguous_specific_group_fails_closed(self):
        seen=[]
        def fetch(url,limit):
            seen.append(url)
            if url.endswith("/robots.txt"):
                return Response(200,"text/plain",b"User-agent: ZEIBAEL-Acquisition\nAllow: /\nUser-agent: ZEIBAEL-Acquisition\nDisallow: /private\n")
            return Response(200,"text/plain",b"ok")
        report=crawl(["https://example.org/private"],{"example.org"},fetch,sleep=lambda _:None)
        self.assertEqual(seen,["https://example.org/robots.txt"])
        self.assertIn(report["records"][0]["status"],{"denied","robots_unavailable"})

    def test_frontier_persistent_storage_limit(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"frontier.db"
            urls=["https://example.org/a","https://example.org/b"]
            seen=[]
            def fetch(url,limit):
                seen.append(url)
                if url.endswith("/robots.txt"):return Response(404,"text/plain",b"")
                return Response(200,"text/plain",b"x"*3000)
            with Frontier(path,{"example.org"},urls,max_depth=0,max_urls=2,
                          max_storage_bytes=1024) as f:
                result=f.run_batch(fetch,batch_size=2,workers=1,sleep=lambda _:None)
                self.assertTrue(result["storage_limit_reached"])
                self.assertFalse(result["complete"])
                self.assertLessEqual(result["record_bytes"],1024)
                self.assertEqual(result["done"],0)
            self.assertEqual(seen,["https://example.org/robots.txt","https://example.org/a"])
            with Frontier(path,{"example.org"},max_depth=0,max_urls=2,max_storage_bytes=1024) as f:
                result=f.run_batch(fetch,batch_size=2,workers=1,sleep=lambda _:None)
                self.assertEqual(result["processed"],0)
                self.assertTrue(result["storage_limit_reached"])
            self.assertEqual(len(seen),2)

if __name__=="__main__":unittest.main()
