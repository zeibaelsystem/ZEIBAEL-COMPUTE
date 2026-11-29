"""Trusted-local acquisition toolkit contracts."""
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

class Toolkit(unittest.TestCase):
    def setUp(self):
        from scripts.acquisition_toolkit import extract_file
        self.extract=extract_file
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_structured_batch(self):
        p=self.root/"sample.json"
        p.write_bytes(b'{"value":42}')
        r=self.extract(p,"json")
        self.assertEqual(r["data"]["data"],{"value":42})
        self.assertEqual(r["sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(r["format"],"json")
        self.assertEqual(r["scope"],"trusted_local_only")
        p=self.root/"sample.csv";p.write_text("name,value\nA,42\n")
        self.assertEqual(self.extract(p,"csv")["data"]["rows"],[["name","value"],["A","42"]])

    def test_archive_inventory_without_extraction(self):
        p=self.root/"sample.zip"
        with zipfile.ZipFile(p,"w") as z:z.writestr("data/example.txt","fixture")
        r=self.extract(p,"zip")
        self.assertEqual(r["data"]["entries"],[{"name":"data/example.txt","bytes":7}])
        self.assertFalse((self.root/"data").exists())
        with zipfile.ZipFile(p,"w") as z:z.writestr("../outside","fixture")
        with self.assertRaises(ValueError):self.extract(p,"zip")

    def test_reject_oversize_unsupported_and_symlink(self):
        p=self.root/"bad";p.write_bytes(b"x"*8_000_001)
        with self.assertRaises(ValueError):self.extract(p,"text")
        with self.assertRaises(ValueError):self.extract(p,"exe")
        link=self.root/"link";link.symlink_to(p)
        with self.assertRaises(ValueError):self.extract(link,"text")

    def test_batch_cli_result(self):
        from scripts.acquisition_toolkit import main
        p=self.root/"source.txt";p.write_text("ZEIBAEL")
        out=self.root/"result.json"
        main(["--trusted-local","--kind","text","--input",str(p),"--output",str(out)])
        self.assertEqual(json.loads(out.read_text())["data"]["text"],"ZEIBAEL")
        with self.assertRaises(FileExistsError):
            main(["--trusted-local","--kind","text","--input",str(p),"--output",str(out)])

if __name__=="__main__":unittest.main()
