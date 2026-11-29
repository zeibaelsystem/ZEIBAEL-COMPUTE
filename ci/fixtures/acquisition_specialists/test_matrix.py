"""Behavior-level fixtures per engine; run one independent family per CI job."""
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

FAMILIES={
"http": {"requests","urllib3","aiohttp","curl","aria2","undici"},
"html": {"lxml","parsel","selectolax","trafilatura","extruct"},
"pdf": {"PyMuPDF","pdfplumber"},
"quality": {"pandas","pyarrow","pandera","rapidfuzz","datasketch"},
"etl": {"dlt","sqlalchemy","fsspec","connectorx"},
"geo": {"geopandas","rasterio","pyogrio","netCDF4","pystac-client"},
"media": {"Pillow","opencv","FFmpeg","ExifTool"},
"ocr": {"OCRmyPDF","Tesseract-ind"},
}
class Matrix(unittest.TestCase):
    def test_family(self):
        self.assertIsNotNone(importlib.util.find_spec("scripts.acquisition_specialists"),"specialist matrix implementation missing")
        from scripts.acquisition_specialists import check_family
        name=os.environ["ZEIBAEL_FAMILY"]
        with tempfile.TemporaryDirectory() as d:
            result=check_family(name,Path(d))
        self.assertEqual(set(result),FAMILIES[name])
        self.assertTrue(all(v.get("status")=="PASS" for v in result.values()),result)
        print("ZEIBAEL_SPECIALISTS="+json.dumps({"family":name,"tools":result},sort_keys=True),flush=True)
if __name__=="__main__":unittest.main(verbosity=2)
