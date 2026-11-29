"""Explicit trusted-local acquisition CLI using existing reviewed adapters.

No URL input, network fetching, hosted services, or automatic execution on
public CI. Run locally with the required pinned adapter dependencies. Files
must be trusted; this is not a hostile-file sandbox. The result is JSON only.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import os
import stat
import zipfile
from pathlib import Path,PurePosixPath

MAX_INPUT=8_000_000
MAX_OUTPUT=8_000_000
TEXT_FORMATS={"html":"text/html","json":"application/json","csv":"text/csv",
              "xml":"application/xml","text":"text/plain"}
OFFICE={"pdf","docx","pptx","xlsx"}
FORMATS=tuple(sorted(set(TEXT_FORMATS)|OFFICE|{"png-ocr","pdf-ocr","warc","feed","parquet","geojson","netcdf","zip","zip-content","tar","tar.gz","pdf-layout"}))

def _zip_inventory(raw):
    entries=[]
    seen=set()
    total=0
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if len(infos)>2000:raise ValueError("ZIP entry limit")
            for info in infos:
                name=info.filename
                p=PurePosixPath(name)
                if (not name or p.is_absolute() or ".." in p.parts or "\\" in name
                    or ":" in name or name in seen or info.flag_bits&1
                    or stat.S_ISLNK(info.external_attr>>16)):
                    raise ValueError("Unsafe archive metadata")
                seen.add(name)
                total+=info.file_size
                if total>64_000_000 or info.file_size>200*max(1,info.compress_size):
                    raise ValueError("ZIP expansion limit")
                if not info.is_dir():
                    entries.append({"name":name,"bytes":info.file_size})
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid ZIP") from exc
    return {"entries":entries,"declared_uncompressed_bytes":total,"extracted":False}

def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Regular local file required")
    flags=os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("Regular local file required")
        raw=f.read(MAX_INPUT+1)
    if not 1<=len(raw)<=MAX_INPUT:
        raise ValueError("Input byte limit")
    return raw

def extract_file(path,kind):
    if kind not in FORMATS:raise ValueError("Unsupported format")
    raw=_read(Path(path))
    if kind in TEXT_FORMATS:
        from scripts.acquisition_core import parse_document
        data=parse_document(raw,TEXT_FORMATS[kind],"https://local.invalid/")
        adapter="acquisition_core"
    elif kind in OFFICE:
        from scripts.acquisition_adapters import extract_document
        data=extract_document(raw,kind)
        adapter="acquisition_adapters"
    elif kind in {"png-ocr","pdf-ocr"}:
        from scripts.acquisition_ocr import extract_ocr
        data=extract_ocr(raw,kind.split("-")[0])
        adapter="acquisition_ocr"
    elif kind in {"zip-content","tar","tar.gz","pdf-layout"}:
        from scripts import acquisition_extended as extended
        data=extended.pdf_layout(raw) if kind=="pdf-layout" else extended.archive_contents(raw,"zip" if kind=="zip-content" else kind)
        adapter="acquisition_extended"
    elif kind=="zip":
        data=_zip_inventory(raw)
        adapter="zipfile_inventory"
    else:
        from scripts import acquisition_data_formats as formats
        readers={"warc":formats.read_warc,"feed":formats.read_feed,
                 "parquet":formats.read_parquet,"geojson":formats.read_geojson,
                 "netcdf":formats.read_netcdf}
        data=readers[kind](raw)
        adapter="acquisition_data_formats"
    result={"format":kind,"adapter":adapter,"scope":"trusted_local_only",
            "sha256":hashlib.sha256(raw).hexdigest(),"input_bytes":len(raw),"data":data}
    # Reject unsupported scalar types or nonfinite values rather than silently
    # coercing them; callers receive an explicit extraction failure.
    _encoded(result)
    return result

def _encoded(result):
    raw=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    if len(raw)>MAX_OUTPUT:raise ValueError("Output byte limit")
    return raw

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trusted-local",action="store_true",required=True)
    p.add_argument("--kind",choices=FORMATS,required=True)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args(argv)
    result=_encoded(extract_file(args.input,args.kind))
    with args.output.open("xb") as out:
        out.write(result)
        out.write(b"\n")

if __name__=="__main__":main()
