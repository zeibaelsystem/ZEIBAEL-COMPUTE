"""Bounded trusted-local specialist document conversion.

No URL inputs, hosted APIs, model downloads or arbitrary dispatch. A preflight
check is not a hostile-document sandbox; callers must use trusted local bytes
and separately authorized isolated runtime.
"""
from __future__ import annotations
import hashlib
import io
import re
import stat
import subprocess
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

MAX_INPUT=8_000_000
MAX_TEXT=500_000
MAX_ZIP_ENTRIES=256
MAX_ZIP_EXPANDED=32_000_000
TIKA_SHA256="f29d4e0d2cff1fc32396f6ac5ce436dfc7b19f9303d3b899e1f56fde85711c96"
FORMATS={"markitdown":{"html","csv"},"docling":{"docx"},"tika":{"html"}}

def _check_docx(raw):
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            if not 1<=len(infos)<=MAX_ZIP_ENTRIES:
                raise ValueError("ZIP entry count limit")
            names=set()
            total=0
            for i in infos:
                p=PurePosixPath(i.filename)
                if (not i.filename or "\\" in i.filename or p.is_absolute() or
                    ".." in p.parts or i.filename in names or i.flag_bits&1 or
                    stat.S_ISLNK(i.external_attr>>16)):
                    raise ValueError("Unsafe ZIP entry")
                names.add(i.filename)
                total+=i.file_size
                if (total>MAX_ZIP_EXPANDED or i.file_size>MAX_INPUT or
                    i.file_size>200*max(1,i.compress_size)):
                    raise ValueError("ZIP expansion limit")
                if i.filename.lower().endswith((".xml",".rels")):
                    with z.open(i) as f:
                        data=f.read(MAX_INPUT+1)
                    if len(data)>MAX_INPUT or re.search(br"<!\s*(DOCTYPE|ENTITY)\b",data.replace(b"\0",b""),re.I):
                        raise ValueError("XML declaration or size prohibited")
            if not {"[Content_Types].xml","word/document.xml"}<=names:
                raise ValueError("Not a DOCX archive")
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError) as exc:
        raise ValueError("Invalid DOCX archive") from exc

def extract(raw,kind,engine,*,tika_jar=None):
    """Convert a bounded trusted local document and retain source-byte hash."""
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_INPUT:
        raise ValueError("Input byte limit")
    if engine not in FORMATS or kind not in FORMATS[engine]:
        raise ValueError("Unreviewed engine or format")
    if kind=="docx":
        _check_docx(raw)
    else:
        raw.decode("utf-8","strict")
    with tempfile.TemporaryDirectory() as directory:
        source=Path(directory)/("fixture."+kind)
        source.write_bytes(raw)
        if engine=="markitdown":
            from markitdown import MarkItDown
            result=MarkItDown(enable_plugins=False).convert_local(str(source))
            text=result.text_content
        elif engine=="docling":
            from docling.document_converter import DocumentConverter
            from docling.datamodel.base_models import InputFormat
            result=DocumentConverter(allowed_formats=[InputFormat.DOCX]).convert(source)
            text=result.document.export_to_markdown()
        else:
            if tika_jar is None:
                raise ValueError("Reviewed Tika jar required")
            jar=Path(tika_jar).resolve(strict=True)
            with jar.open("rb") as f:
                digest=hashlib.file_digest(f,"sha256").hexdigest()
            if digest!=TIKA_SHA256:
                raise ValueError("Tika jar digest mismatch")
            result=subprocess.run(["java","-Xmx256m","-jar",str(jar),"--text",str(source)],
                                  cwd=directory,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                                  timeout=30,check=True)
            text=result.stdout.decode("utf-8","strict")
        if not isinstance(text,str) or not text.strip() or len(text.encode("utf-8"))>MAX_TEXT:
            raise ValueError("Invalid or oversized extraction")
        return {"engine":engine,"format":kind,"text":text,"sha256":hashlib.sha256(raw).hexdigest(),
                "scope":"trusted_local_only"}
