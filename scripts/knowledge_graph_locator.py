"""Read a pinned federated locator manifest and verify each on-demand shard.

The caller supplies an authorized byte reader pinned to a trusted manifest revision.
This verifies content identity, not live source freshness, edge supersession, or
authorization. No network, credentials, publication, or private data.
"""
from copy import deepcopy
import hashlib
import json
import re

def _require(ok, message):
    if not ok:
        raise ValueError(message)

def _path(value):
    return (isinstance(value,str) and bool(value) and "\\" not in value
            and all(p not in ("",".","..") for p in value.split("/")))

def _hex(value,n):
    return isinstance(value,str) and re.fullmatch("[0-9a-f]{"+str(n)+"}",value) is not None

def _prefix(key):
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[0]

def _unique_object(pairs):
    obj={}
    for k,v in pairs:
        _require(k not in obj,"duplicate JSON key")
        obj[k]=v
    return obj

class LocatorReader:
    """Bounded exact lookup; source records remain raw, never inferred edges."""
    def __init__(self,manifest,read_file):
        _require(isinstance(manifest,dict) and callable(read_file),"invalid inputs")
        _require(manifest.get("schema_version")==1 and manifest.get("hash")=="SHA-256 UTF-8 exact node ID first hex digit","unsupported locator manifest")
        self.manifest=deepcopy(manifest)
        self.read_file=read_file
        self.sources=self.manifest.get("source_table")
        shards=self.manifest.get("shards")
        counts=self.manifest.get("counts")
        _require(isinstance(self.sources,list) and isinstance(shards,list) and isinstance(counts,dict),"invalid manifest tables")
        _require(type(counts.get("source_shards")) is int and counts["source_shards"]==len(self.sources),"source count mismatch")
        paths=set()
        for meta in self.sources:
            _require(isinstance(meta,dict) and _path(meta.get("path")),"invalid source path")
            _require(meta["path"] not in paths,"duplicate source path")
            paths.add(meta["path"])
            _require(("sha256" in meta or "blob" in meta) and
                     ("sha256" not in meta or _hex(meta["sha256"],64)) and
                     ("blob" not in meta or _hex(meta["blob"],40)),"invalid source identity")
        self.buckets={}
        for meta in shards:
            _require(isinstance(meta,dict) and _path(meta.get("path")),"invalid locator path")
            path=meta["path"]
            match=re.fullmatch(r"([0-9a-f])\.json",path.rsplit("/",1)[-1])
            _require(match is not None and path not in paths,"invalid bucket path")
            prefix=match.group(1)
            _require(prefix not in self.buckets and _hex(meta.get("sha256"),64)
                     and type(meta.get("count")) is int and meta["count"]>=0,"invalid bucket metadata")
            paths.add(path)
            self.buckets[prefix]=meta
        _require(type(counts.get("nodes")) is int and counts["nodes"]==sum(m["count"] for m in self.buckets.values()),"node count mismatch")
        self.cache={}

    def _read(self,meta):
        path=meta["path"]
        if path not in self.cache:
            try:
                data=self.read_file(path)
            except (KeyError,OSError) as exc:
                raise ValueError("missing shard: "+path) from exc
            _require(isinstance(data,bytes),"reader must return exact bytes")
            if "sha256" in meta:
                _require(hashlib.sha256(data).hexdigest()==meta["sha256"],"SHA-256 mismatch: "+path)
            if "blob" in meta:
                obj=b"blob "+str(len(data)).encode("ascii")+b"\0"+data
                _require(hashlib.sha1(obj,usedforsecurity=False).hexdigest()==meta["blob"],"Git blob mismatch: "+path)
            try:
                parsed=json.loads(data,object_pairs_hook=_unique_object)
            except (UnicodeError,ValueError) as exc:
                raise ValueError("invalid JSON shard: "+path) from exc
            _require(isinstance(parsed,dict),"invalid shard root")
            self.cache[path]=parsed
        return self.cache[path]

    def lookup(self,node_id):
        _require(isinstance(node_id,str) and bool(node_id),"invalid exact ID")
        prefix=_prefix(node_id)
        meta=self.buckets.get(prefix)
        if meta is None:
            return None
        rows=self._read(meta)
        _require(len(rows)==meta["count"],"bucket count mismatch")
        for key,row in rows.items():
            _require(_prefix(key)==prefix and isinstance(row,dict),"invalid bucket row")
            _require(isinstance(row.get("kind"),str) and isinstance(row.get("label"),str)
                     and type(row.get("degree")) is int and row["degree"]>=0,"invalid locator metadata")
            loc=row.get("locations")
            _require(isinstance(loc,list) and all(type(i) is int and 0<=i<len(self.sources) for i in loc),"invalid source locations")
            _require(len(loc)==len(set(loc)),"duplicate source location")
        return deepcopy(rows.get(node_id))

    def read_sources(self,node_id,*,max_sources=32):
        """Return all referenced verified source records or fail before partial read."""
        _require(type(max_sources) is int and max_sources>0,"invalid source budget")
        row=self.lookup(node_id)
        _require(row is not None,"unknown node")
        _require(len(row["locations"])<=max_sources,"source budget exceeded")
        return [{"index":i,"path":self.sources[i]["path"],"data":deepcopy(self._read(self.sources[i]))}
                for i in row["locations"]]
