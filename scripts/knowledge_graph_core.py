"""Deterministic graph primitives. No I/O, network or provider authorization."""
import json
import re
from urllib.parse import quote
from pathlib import PurePosixPath

STATUSES = frozenset(("declared","observed","candidate","verified"))
TOKEN = re.compile(r"[a-z][a-z0-9_]*")
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")

def canonical_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(",", ":"), allow_nan=False)+"\n").encode("utf-8")

def stable_id(kind,key):
    if not isinstance(kind,str) or TOKEN.fullmatch(kind) is None:
        raise ValueError("invalid kind")
    if not isinstance(key,str) or not key or not key.strip():
        raise ValueError("empty key")
    return kind+":"+quote(key,safe="")

def normalize_skill_uri(uri):
    if not isinstance(uri,str) or not uri:
        raise ValueError("invalid URI")
    if uri.startswith("skills://plugins/") and uri.lower().endswith("/skill.md"):
        return uri[:-9]
    return uri

def _evidence(items):
    if not isinstance(items,list) or not items:
        raise ValueError("missing evidence")
    result={}
    for item in items:
        if not isinstance(item,dict) or any(not isinstance(item.get(k),str) or not item[k].strip()
              for k in ("source","path","revision","selector")):
            raise ValueError("invalid evidence")
        path=item["path"]
        if (PurePosixPath(path).is_absolute() or ".." in path.split("/") or "\\" in path
                or any(part in ("",".") for part in path.split("/"))):
            raise ValueError("invalid evidence path")
        if not SHA.fullmatch(item["revision"]):
            raise ValueError("evidence revision must be pinned")
        if set(item) != {"source","path","revision","selector"}:
            raise ValueError("unsupported evidence field")
        result[canonical_bytes(item)] = dict(item)
    return [result[k] for k in sorted(result)]

def _merge(table,key,record):
    if key not in table:
        table[key] = record
        return
    old = table[key]
    if canonical_bytes({k:v for k,v in old.items() if k!="evidence"}) != canonical_bytes({k:v for k,v in record.items() if k!="evidence"}):
        raise ValueError("conflicting record: "+str(key))
    old["evidence"] = _evidence(old["evidence"]+record["evidence"])

def validate_graph(nodes, edges):
    """Validate a complete projection, not semantic truth of source claims.

    Verified operation edges are deliberately unsupported in this initial
    structural contract; a separate evidence admission layer must prove them.
    """
    ns,es={},{}
    for n in nodes:
        if not isinstance(n,dict) or set(n) != {"id","kind","key","label","observation","evidence"}:
            raise ValueError("invalid node schema")
        if n["id"] != stable_id(n["kind"],n["key"]):
            raise ValueError("invalid node ID")
        if not isinstance(n["label"],str) or not n["label"].strip():
            raise ValueError("invalid label")
        if n["observation"] not in ("declared","observed","candidate"):
            raise ValueError("invalid observation")
        _merge(ns,n["id"],dict(n,evidence=_evidence(n["evidence"])))
    linked=set()
    for e in edges:
        if not isinstance(e,dict) or set(e)!={"from","to","relation","status","evidence"}:
            raise ValueError("invalid edge schema")
        if not isinstance(e["from"],str) or not isinstance(e["to"],str) or e["from"] not in ns or e["to"] not in ns:
            raise ValueError("missing endpoint")
        if not isinstance(e["relation"],str) or TOKEN.fullmatch(e["relation"]) is None:
            raise ValueError("invalid relation")
        if e["status"] not in ("declared","observed","candidate"):
            raise ValueError("unsupported edge status; scoped verification is separate")
        key=(e["from"],e["relation"],e["to"])
        _merge(es,key,dict(e,evidence=_evidence(e["evidence"])))
        linked.update((e["from"],e["to"]))
    return {"nodes":[ns[k] for k in sorted(ns)],"edges":[es[k] for k in sorted(es)],
            "isolated_ids":sorted(set(ns)-linked)}
