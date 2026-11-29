"""Independent specialist verification with fixed synthetic inputs.

This is development evidence, not a production adapter dispatcher. Only call
on reviewed local fixtures inside an unprivileged isolated network namespace.
No credentials, public targets, hosted APIs, or private user files.
"""
from __future__ import annotations
import asyncio
import io
import json
import os
import subprocess
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from importlib.metadata import version

BODY=b'{"value":42}'
HTML=b'''<!doctype html><html><head><title>Acquisition sample</title>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"ZEIBAEL"}</script></head>
<body><main><article><h1>ZEIBAEL ARTICLE</h1><p>This is a representative synthetic article about local document acquisition and data processing. It contains a deterministic marker and ordinary paragraphs for the extraction engine. The fixture is authorized and is intentionally small, with no external assets.</p>
<p>Data extraction preserves the meaningful content of this paragraph. Each test compares the exact expected values so that installation alone cannot pass a capability check. This document exists exclusively for offline software validation.</p><a href="/next">Next</a></article></main></body></html>'''

def _pass(package,scope):
    return {"status":"PASS","version":version(package),"scope":scope}

def _cmd(args,root,timeout=45):
    result=subprocess.run(args,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE,timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed: "+result.stderr.decode("utf-8","replace")[-1500:])
    if len(result.stdout)>2_000_000:raise ValueError("fixture output limit")
    return result.stdout

@contextmanager
def _site(responses):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            kind,body=responses.get(self.path,("text/plain",b""))
            self.send_response(200 if self.path in responses else 404)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self,*args):pass
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:yield f"http://127.0.0.1:{server.server_port}"
        finally:server.shutdown();thread.join()

def _http(root):
    import requests,urllib3,aiohttp
    result={}
    with _site({"/data":("application/json",BODY)}) as base:
        url=base+"/data"
        with requests.Session() as s:
            s.trust_env=False
            r=s.get(url,timeout=5,allow_redirects=False)
            assert r.status_code==200 and r.content==BODY
        result["requests"]=_pass("requests","loopback HTTP response")
        pool=urllib3.PoolManager(timeout=urllib3.Timeout(total=5),retries=False)
        try:
            r=pool.request("GET",url,redirect=False)
            assert r.status==200 and r.data==BODY
        finally:pool.clear()
        result["urllib3"]=_pass("urllib3","loopback pooled HTTP")
        async def fetch():
            async with aiohttp.ClientSession(trust_env=False,timeout=aiohttp.ClientTimeout(total=5)) as s:
                async with s.get(url,allow_redirects=False) as r:
                    assert r.status==200 and await r.read()==BODY
        asyncio.run(fetch())
        result["aiohttp"]=_pass("aiohttp","loopback asynchronous HTTP")
        assert _cmd(["curl","--fail","--silent","--show-error","--max-time","5","--noproxy","*",url],root)==BODY
        result["curl"]={"status":"PASS","version":_cmd(["curl","--version"],root).decode().splitlines()[0],"scope":"loopback HTTP bytes"}
        _cmd(["aria2c","--no-conf=true","--max-tries=1","--timeout=5","--connect-timeout=5","--split=1","--max-connection-per-server=1","--allow-overwrite=true","--auto-file-renaming=false","--dir="+str(root),"--out=download.json",url],root)
        assert (root/"download.json").read_bytes()==BODY
        result["aria2"]={"status":"PASS","version":_cmd(["aria2c","--version"],root).decode().splitlines()[0],"scope":"bounded loopback download"}
        js=Path(__file__).resolve().parents[1]/"ci/fixtures/acquisition_specialists/undici.cjs"
        out=_cmd([os.environ.get("ZEIBAEL_NODE","node"),str(js),url],root)
        result["undici"]={"status":"PASS","version":json.loads(out)["version"],"scope":"loopback native Node HTTP"}
    return result

def _html(root):
    import lxml.html
    from parsel import Selector
    from selectolax.lexbor import LexborHTMLParser as HTMLParser
    import trafilatura,extruct
    assert lxml.html.fromstring(HTML).xpath("//h1/text()")==["ZEIBAEL ARTICLE"]
    assert Selector(text=HTML.decode()).css("h1::text").get()=="ZEIBAEL ARTICLE"
    assert HTMLParser(HTML).css_first("h1").text()=="ZEIBAEL ARTICLE"
    body=trafilatura.extract(HTML.decode(),favor_recall=True)
    assert body and "deterministic marker" in body,body
    product=extruct.extract(HTML.decode(),syntaxes=["json-ld"])["json-ld"]
    assert product[0]["name"]=="ZEIBAEL"
    return {p:_pass(p,scope) for p,scope in [
        ("lxml","XPath"),("parsel","CSS selectors"),("selectolax","HTML DOM selector"),
        ("trafilatura","article body extraction"),("extruct","JSON-LD structured extraction")]}

def _pdf(root):
    import fitz,pdfplumber
    with fitz.open() as doc:
        page=doc.new_page()
        page.insert_text((72,72),"ZEIBAEL PDF 12345")
        raw=doc.tobytes()
    with fitz.open(stream=raw,filetype="pdf") as doc:
        assert "ZEIBAEL PDF 12345" in doc[0].get_text()
    with pdfplumber.open(io.BytesIO(raw)) as doc:
        assert "ZEIBAEL PDF 12345" in doc.pages[0].extract_text()
        assert len(doc.pages[0].chars)>0
    return {"PyMuPDF":_pass("PyMuPDF","PDF text creation and extraction"),
            "pdfplumber":_pass("pdfplumber","character-level and page text extraction")}

def _quality(root):
    import pandas as pd
    import pyarrow as pa
    import pyarrow.parquet as pq
    import pandera.pandas as pda
    from rapidfuzz.fuzz import ratio
    from datasketch import MinHash
    frame=pd.DataFrame({"id":[1,2],"value":[10,20]})
    assert frame["value"].sum()==30
    table=pa.Table.from_pandas(frame,preserve_index=False)
    path=root/"fixture.parquet"
    pq.write_table(table,path)
    assert pq.read_table(path).to_pylist()==[{"id":1,"value":10},{"id":2,"value":20}]
    schema=pda.DataFrameSchema({"id":pda.Column(int,unique=True),"value":pda.Column(int,pda.Check.ge(0))})
    schema.validate(frame)
    try:schema.validate(pd.DataFrame({"id":[1,1],"value":[10,-1]}))
    except pda.errors.SchemaError:pass
    else:raise AssertionError("invalid schema accepted")
    assert ratio("ZEIBAEL","ZEIBAEL")==100 and ratio("ZEIBAEL","test")<50
    a,b=MinHash(num_perm=64),MinHash(num_perm=64)
    for token in [b"alpha",b"beta"]:a.update(token);b.update(token)
    assert a.jaccard(b)==1
    return {p:_pass(p,scope) for p,scope in [
      ("pandas","tabular arithmetic"),("pyarrow","Parquet round-trip"),("pandera","schema validation and rejection"),
      ("rapidfuzz","string similarity"),("datasketch","MinHash dedup fingerprint")]}

def _etl(root):
    import dlt,sqlalchemy as sa,fsspec,connectorx as cx
    import sqlite3
    db=root/"fixture.db"
    eng=sa.create_engine("sqlite:///"+str(db))
    try:
        with eng.begin() as connection:
            connection.execute(sa.text("CREATE TABLE records (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)"))
            connection.execute(sa.text("INSERT INTO records VALUES (1,42),(2,43)"))
            assert connection.execute(sa.text("SELECT SUM(value) FROM records")).scalar()==85
    finally:eng.dispose()
    df=cx.read_sql("sqlite://"+str(db),"SELECT id,value FROM records ORDER BY id")
    assert list(df["value"])==[42,43]
    with fsspec.open(str(root/"local.txt"),"wb") as f:f.write(b"fixture")
    with fsspec.open(str(root/"local.txt"),"rb") as f:assert f.read()==b"fixture"
    old=os.getcwd()
    os.chdir(root)
    try:
        pipeline=dlt.pipeline(pipeline_name="zeibael_fixture",destination=dlt.destinations.duckdb(str(root/"etl.duckdb")),
                              dataset_name="fixture",pipelines_dir=str(root/"pipelines"))
        info=pipeline.run([{"id":1,"value":42},{"id":2,"value":43}],table_name="records",write_disposition="replace")
        assert not info.has_failed_jobs
        with pipeline.sql_client() as client:
            assert client.execute_sql("SELECT SUM(value) FROM records")[0][0]==85
    finally:os.chdir(old)
    return {p:_pass(p,scope) for p,scope in [
      ("dlt","local ETL into DuckDB"),("sqlalchemy","SQLite transaction"),
      ("fsspec","local filesystem roundtrip"),("connectorx","SQLite-to-dataframe ingestion")]}

def _geo(root):
    import geopandas as gpd,rasterio,pyogrio,netCDF4
    import numpy as np
    from shapely.geometry import Point
    from rasterio.transform import from_origin
    from pystac_client import Client
    gdf=gpd.GeoDataFrame({"id":[1]},geometry=[Point(101.4,0.5)],crs="EPSG:4326")
    assert gdf.to_crs("EPSG:3857").geometry.iloc[0].x>10_000_000
    geo=root/"points.geojson"
    pyogrio.write_dataframe(gdf,geo,driver="GeoJSON")
    loaded=pyogrio.read_dataframe(geo)
    assert loaded.geometry.iloc[0].equals(gdf.geometry.iloc[0])
    tif=root/"raster.tif"
    with rasterio.open(tif,"w",driver="GTiff",height=2,width=2,count=1,dtype="uint8",
                       crs="EPSG:4326",transform=from_origin(101,1,.1,.1)) as d:
        d.write(np.array([[1,2],[3,4]],dtype="uint8"),1)
    with rasterio.open(tif) as d:assert int(d.read(1).sum())==10
    nc=root/"sample.nc"
    with netCDF4.Dataset(nc,"w") as d:
        d.createDimension("x",2)
        d.createVariable("temperature","f4",("x",))[:]=[21.,22.]
    with netCDF4.Dataset(nc) as d:assert list(d["temperature"][:])==[21.,22.]
    catalog={"type":"Catalog","id":"fixture","stac_version":"1.0.0","description":"Local fixture",
             "conformsTo":["https://api.stacspec.org/v1.0.0/core"],"links":[]}
    with _site({"/":("application/json",json.dumps(catalog).encode())}) as base:
        client=Client.open(base+"/")
        assert client.id=="fixture"
    return {p:_pass(p,scope) for p,scope in [
      ("geopandas","CRS transformation"),("rasterio","GeoTIFF roundtrip"),("pyogrio","GeoJSON read/write"),
      ("netCDF4","NetCDF scientific variable read/write"),("pystac-client","local STAC catalog retrieval")]}

def _media(root):
    from PIL import Image
    import cv2
    import numpy as np
    path=root/"sample.jpg"
    exif=Image.Exif()
    exif[270]="ZEIBAEL FIXTURE"
    Image.new("RGB",(64,32),(255,0,0)).save(path,exif=exif)
    with Image.open(path) as img:
        assert img.size==(64,32) and img.getexif()[270]=="ZEIBAEL FIXTURE"
    arr=cv2.imread(str(path))
    assert arr.shape==(32,64,3) and arr[:,:,2].mean()>200
    wav=root/"sample.wav"
    _cmd(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=440:duration=1","-y",str(wav)],root)
    probe=json.loads(_cmd(["ffprobe","-v","error","-show_streams","-of","json",str(wav)],root))
    assert probe["streams"][0]["codec_type"]=="audio"
    meta=json.loads(_cmd(["exiftool","-json",str(path)],root))
    assert meta[0]["ImageDescription"]=="ZEIBAEL FIXTURE"
    return {"Pillow":_pass("Pillow","image and EXIF roundtrip"),
            "opencv":_pass("opencv-python-headless","pixel and dimension extraction"),
            "FFmpeg":{"status":"PASS","version":_cmd(["ffmpeg","-version"],root).decode().splitlines()[0],"scope":"audio creation and stream metadata"},
            "ExifTool":{"status":"PASS","version":_cmd(["exiftool","-ver"],root).decode().strip(),"scope":"EXIF metadata extraction"}}

def _ocr(root):
    from PIL import Image,ImageDraw,ImageFont
    img=Image.new("RGB",(1800,500),"white")
    draw=ImageDraw.Draw(img)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",72)
    draw.text((50,80),"Data pengujian ZEIBAEL 12345",font=font,fill="black")
    png=root/"input.png";img.save(png)
    text=_cmd(["tesseract",str(png),"stdout","-l","ind","--psm","6"],root).decode("utf-8")
    assert "12345" in text and "pengujian" in text.lower(),text
    source=root/"input.pdf";img.save(source,resolution=150)
    target=root/"ocr.pdf"
    _cmd([sys.executable,"-m","ocrmypdf","-l","ind","--output-type","pdf","--optimize","0","--jobs","1",str(source),str(target)],root,timeout=90)
    text=_cmd(["pdftotext",str(target),"-"],root).decode("utf-8")
    assert "12345" in text and "pengujian" in text.lower(),text
    return {"OCRmyPDF":_pass("ocrmypdf","searchable PDF from Indonesian raster fixture"),
            "Tesseract-ind":{"status":"PASS","version":_cmd(["tesseract","--version"],root).decode().splitlines()[0],"scope":"Indonesian OCR language data"}}

FAMILIES={"http":_http,"html":_html,"pdf":_pdf,"quality":_quality,"etl":_etl,"geo":_geo,"media":_media,"ocr":_ocr}

def check_family(name,root):
    if name not in FAMILIES or not isinstance(root,Path) or not root.is_dir():
        raise ValueError("Reviewed fixture family and local directory required")
    return FAMILIES[name](root)
