"""Practical bounded acquisition operations using existing local engines.

Trusted files and explicitly authorized public sources only. No hosted service
or automatic public runner inputs. WARC capture is HTTP capture, not browser
session replay. All archive content remains in memory, never unpacked to disk.
"""
from __future__ import annotations
import base64
import gzip
import hashlib
import io
import json
import re
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path,PurePosixPath

MAX_INPUT=8_000_000
MAX_EXPANDED=16_000_000
MAX_CONTENT=4_000_000
MAX_ENTRIES=1000

def _bytes(raw):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_INPUT:
        raise ValueError("Input byte limit")
    return raw

def archive_contents(raw,kind):
    """Read bounded file contents and metadata without filesystem extraction."""
    from scripts.acquisition_toolkit import _zip_inventory
    raw=_bytes(raw)
    seen=set()
    output=[]
    total=0
    def add(name,size,reader):
        nonlocal total
        p=PurePosixPath(name)
        if (not name or p.is_absolute() or ".." in p.parts or "\\" in name
            or ":" in name or name in seen or any(ord(c)<32 for c in name)):
            raise ValueError("Unsafe archive entry")
        seen.add(name)
        if len(seen)>MAX_ENTRIES or size<0 or total+size>MAX_CONTENT:
            raise ValueError("Archive content budget")
        body=reader(size+1)
        if len(body)!=size:raise ValueError("Entry length mismatch")
        total+=size
        output.append({"name":name,"bytes":size,"sha256":hashlib.sha256(body).hexdigest(),
                       "base64":base64.b64encode(body).decode("ascii")})
    if kind=="zip":
        _zip_inventory(raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for member in z.infolist():
                if member.is_dir():continue
                with z.open(member) as stream:
                    add(member.filename,member.file_size,stream.read)
    elif kind in {"tar","tar.gz"}:
        if kind=="tar.gz":
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                raw=stream.read(MAX_EXPANDED+1)
            if len(raw)>MAX_EXPANDED:raise ValueError("Expanded archive limit")
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r:") as t:
            for i,member in enumerate(t):
                if i>=MAX_ENTRIES:raise ValueError("Archive entry limit")
                if member.isdir():continue
                if not member.isfile() or member.issparse():
                    raise ValueError("Unsupported archive member")
                with t.extractfile(member) as stream:
                    add(member.name,member.size,stream.read)
    else:raise ValueError("Unsupported archive format")
    return output

def pdf_layout(raw):
    """Extract bounded geometric words and ruling-based tables from trusted PDF."""
    import pdfplumber
    raw=_bytes(raw)
    if not raw.startswith(b"%PDF-"):raise ValueError("PDF signature")
    result=[]
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        if len(pdf.pages)>20:raise ValueError("PDF page limit")
        cells=0
        for i,page in enumerate(pdf.pages):
            if len(page.chars)>100_000:raise ValueError("PDF character limit")
            words=page.extract_words()
            if len(words)>10000:raise ValueError("PDF word limit")
            tables=page.extract_tables()
            cells+=sum(len(row) for table in tables for row in table)
            if cells>50000:raise ValueError("PDF cell limit")
            result.append({"page":i+1,"words":[{k:w[k] for k in ("text","x0","x1","top","bottom")} for w in words],
                           "tables":tables})
            if len(json.dumps(result,ensure_ascii=False).encode())>8_000_000:
                raise ValueError("PDF layout output limit")
    return result

def query_local_index(raw,host,*,limit=100):
    """Query a locally supplied Common Crawl-schema Parquet index shard."""
    from scripts.acquisition_core import canonical_url
    import duckdb
    raw=_bytes(raw)
    canonical_url("https://"+host+"/",{host})
    if type(limit) is not int or not 1<=limit<=1000:raise ValueError("Index row limit")
    if not raw.startswith(b"PAR1") or not raw.endswith(b"PAR1"):
        raise ValueError("Parquet signature")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"index.parquet"
        path.write_bytes(raw)
        con=duckdb.connect(":memory:",config={"autoinstall_known_extensions":"false",
                            "autoload_known_extensions":"false","threads":"1","memory_limit":"128MB"})
        try:
            cur=con.execute("""SELECT url,warc_filename,warc_record_offset,warc_record_length
                FROM read_parquet(?) WHERE url_host_name=? AND fetch_status=200 LIMIT ?""",
                [str(path),host,limit])
            names=[c[0] for c in cur.description]
            return [dict(zip(names,row)) for row in cur.fetchall()]
        finally:con.close()

def capture_web(seeds,hosts,*,fetch=None,sleep=time.sleep,max_pages=10,max_depth=2):
    """Capture authorized successful HTTP responses as a bounded gzip WARC.

    Explicit reviewed source access is the caller's responsibility. No
    redirects, credentials or cookies. Uses the existing core source policy.
    Only successful bounded responses are archived; failed and denied URLs
    remain in the report. Normalized HTTP headers, not a wire-level capture.
    """
    from scripts.acquisition_core import crawl,fetch_https,Response,canonical_url
    from warcio.warcwriter import WARCWriter
    from warcio.statusandheaders import StatusAndHeaders
    hosts=frozenset(hosts)
    if type(max_pages) is not int or not 1<=max_pages<=20:raise ValueError("Capture page limit")
    transport=fetch_https if fetch is None else fetch
    stream=io.BytesIO()
    writer=WARCWriter(stream,gzip=True)
    captured=[]
    def capture(url,limit):
        reply=transport(url,limit)
        if not isinstance(reply,Response):raise ValueError("Invalid response")
        if (not url.endswith("/robots.txt") and reply.status==200 and len(reply.body)<=limit
            and len(reply.body)<=256000 and len(captured)<max_pages):
            canonical_url(url,hosts)
            if not isinstance(reply.content_type,str) or not re.fullmatch(r"[\x20-\x7e]{1,200}",reply.content_type):
                raise ValueError("Invalid content type")
            headers=StatusAndHeaders("200 OK",[("Content-Type",reply.content_type)],protocol="HTTP/1.1")
            rec=writer.create_warc_record(url,"response",payload=io.BytesIO(reply.body),
                         length=len(reply.body),http_headers=headers)
            writer.write_record(rec)
            if stream.tell()>MAX_INPUT:raise ValueError("WARC byte limit")
            captured.append(url)
        return reply
    report=crawl(seeds,hosts,capture,max_pages=max_pages,max_depth=max_depth,
                 max_bytes=256000,max_total_bytes=4_000_000,sleep=sleep)
    report["captured"]=len(captured)
    report["captured_urls"]=captured
    return stream.getvalue(),report

def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--authorized-public",action="store_true",required=True)
    p.add_argument("--host",action="append",required=True)
    p.add_argument("--seed",action="append",required=True)
    p.add_argument("--warc",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--max-pages",type=int,default=10)
    args=p.parse_args(argv)
    if args.warc.resolve()==args.report.resolve() or args.warc.exists() or args.report.exists():
        raise FileExistsError("Use distinct new output files")
    raw,report=capture_web(args.seed,args.host,max_pages=args.max_pages)
    with args.warc.open("xb") as f:f.write(raw)
    with args.report.open("x",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,allow_nan=False)
if __name__=="__main__":main()
