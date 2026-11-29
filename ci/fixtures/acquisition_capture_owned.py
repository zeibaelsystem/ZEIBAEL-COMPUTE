"""Capture two reviewed owned public resources into a real WARC artifact."""
import hashlib
import json
import os
from pathlib import Path
from ci.fixtures.acquisition_live_smoke import HOST,TARGETS
from scripts.acquisition_extended import capture_web
from scripts.acquisition_data_formats import read_warc

def main():
    raw,report=capture_web(TARGETS,{HOST},max_pages=2,max_depth=0)
    assert report["captured"]==2 and report["complete"],report
    records=read_warc(raw)
    assert [r["url"] for r in records]==TARGETS,records
    assert all(r["http_status"]=="200" and r["status"]=="ok" for r in records)
    by_url={r["url"]:r for r in report["records"]}
    assert all(r["sha256"]==by_url[r["url"]]["sha256"] for r in records)
    out=Path(os.environ["ZEIBAEL_OUTPUT_DIR"])/"files"
    out.mkdir(parents=True,exist_ok=True)
    (out/"owned-public.warc.gz").write_bytes(raw)
    summary={"captured":len(records),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
             "records":[{"url":r["url"],"sha256":r["sha256"],"captured_at":r["captured_at"]} for r in records]}
    (out/"capture.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    print("ZEIBAEL_WARC_CAPTURE="+json.dumps(summary),flush=True)
if __name__=="__main__":main()
