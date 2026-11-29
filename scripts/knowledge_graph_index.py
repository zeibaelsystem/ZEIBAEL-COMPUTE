"""Deterministic text shards and bounded read-only traversal, stdlib only."""
from collections import defaultdict, deque
import hashlib
import json
import re
from scripts.knowledge_graph_core import canonical_bytes, validate_graph

KINDS=("nodes","edges","adjacency","keywords")

def _hash_bytes(data):
    return hashlib.sha256(data).hexdigest()

def _digest(key):
    return _hash_bytes(key.encode("utf-8"))

def _edge_key(edge):
    return canonical_bytes([edge["from"],edge["relation"],edge["to"]]).decode("utf-8").rstrip("\n")

def _words(text):
    return set(re.findall(r"[^\W_]+",text.casefold(),flags=re.UNICODE))

def _shard(records,category,target,maximum,files):
    entries={}
    def split(prefix,group):
        data=canonical_bytes(dict(sorted(group.items())))
        if len(data)<=target or (len(group)==1 and len(data)<=maximum):
            path=f"{category}/{prefix}.json"
            files[path]=data
            entries[prefix]={"path":path,"sha256":_hash_bytes(data),"count":len(group),"bytes":len(data)}
            return
        if len(group)==1 or len(prefix)>=64:
            raise ValueError("oversize indivisible index entry")
        buckets=defaultdict(dict)
        for k,v in group.items():
            buckets[_digest(k)[len(prefix)]][k]=v
        for suffix,b in sorted(buckets.items()):
            split(prefix+suffix,b)
    first=defaultdict(dict)
    for k,v in records.items():
        first[_digest(k)[0]][k]=v
    for prefix,group in sorted(first.items()):
        split(prefix,group)
    return entries

def build_snapshot(graph,source_revisions,target_bytes=128*1024,max_bytes=512*1024):
    """Single-repository v1; revisions keyed by relative path.
    Callers with multiple repositories must namespace paths before projection.
    Returns immutable-by-convention byte mapping; writes are a caller concern.
    """
    if not isinstance(source_revisions,dict) or not source_revisions:
        raise ValueError("missing source revisions")
    if type(target_bytes) is not int or type(max_bytes) is not int or not 256<=target_bytes<=max_bytes<=512*1024:
        raise ValueError("invalid shard budget")
    graph=validate_graph(graph["nodes"],graph["edges"])
    source_names=set()
    for record in graph["nodes"]+graph["edges"]:
        for e in record["evidence"]:
            source_names.add(e["source"])
            if source_revisions.get(e["path"])!=e["revision"]:
                raise ValueError("unbound evidence source revision")
    if len(source_names)>1:
        raise ValueError("v1 snapshot accepts one repository identity")
    nodes={n["id"]:n for n in graph["nodes"]}
    edges={_edge_key(e):e for e in graph["edges"]}
    adjacency={n:[] for n in nodes}
    keywords=defaultdict(list)
    for key,e in edges.items():
        adjacency[e["from"]].append(key)
        if e["to"]!=e["from"]:
            adjacency[e["to"]].append(key)
    for n in nodes.values():
        for word in _words(n["key"]+" "+n["label"]+" "+n["kind"]):
            keywords[word].append(n["id"])
    categories={"nodes":nodes,"edges":edges,
                "adjacency":{k:sorted(v) for k,v in adjacency.items()},
                "keywords":{k:sorted(v) for k,v in keywords.items()}}
    files={}
    shard_map={k:_shard(categories[k],k,target_bytes,max_bytes,files) for k in KINDS}
    manifest={"schema_version":1,"source_revisions":source_revisions,"shards":shard_map,
              "counts":{"nodes":len(nodes),"edges":len(edges),"isolates":len(graph["isolated_ids"])}}
    files["manifest.json"]=canonical_bytes(manifest)
    return dict(sorted(files.items()))

def changed_paths(old,new):
    return sorted(k for k in old.keys()|new.keys() if old.get(k)!=new.get(k))

class GraphReader:
    """Load only referenced verified shards. No network or writes in the reader."""
    def __init__(self,manifest_bytes,read_file,current_revisions):
        try:
            self.manifest=json.loads(manifest_bytes)
            if self.manifest["schema_version"]!=1 or self.manifest["source_revisions"]!=current_revisions:
                raise ValueError("stale or unsupported snapshot")
            if set(self.manifest["shards"])!=set(KINDS):
                raise ValueError("missing shard categories")
            for category,items in self.manifest["shards"].items():
                prefixes=set(items)
                for prefix,meta in items.items():
                    if (not re.fullmatch(r"[0-9a-f]{1,64}",prefix) or
                        any(prefix[:i] in prefixes for i in range(1,len(prefix))) or
                        meta["path"]!=f"{category}/{prefix}.json" or
                        not re.fullmatch(r"[0-9a-f]{64}",meta["sha256"]) or
                        type(meta["bytes"]) is not int or not 0<meta["bytes"]<=512*1024 or
                        type(meta["count"]) is not int or meta["count"]<1):
                        raise ValueError("invalid shard metadata")
        except (KeyError,TypeError,AttributeError) as exc:
            raise ValueError("invalid manifest") from exc
        self.read_file=read_file
        self.cache={}
        self.metrics={"reads":1,"bytes":len(manifest_bytes)}

    def _get(self,category,key):
        digest=_digest(key)
        items=self.manifest["shards"][category]
        prefix=next((digest[:i] for i in range(1,65) if digest[:i] in items),None)
        if prefix is None:
            return None
        meta=items[prefix]
        path=meta["path"]
        if path not in self.cache:
            try:
                data=self.read_file(path)
            except (KeyError,OSError) as exc:
                raise ValueError("missing shard: "+path) from exc
            if not isinstance(data,bytes) or len(data)!=meta["bytes"] or _hash_bytes(data)!=meta["sha256"]:
                raise ValueError("corrupt shard: "+path)
            parsed=json.loads(data)
            if not isinstance(parsed,dict) or len(parsed)!=meta["count"] or any(not _digest(k).startswith(prefix) for k in parsed):
                raise ValueError("invalid shard records: "+path)
            self.cache[path]=parsed
            self.metrics["reads"]+=1
            self.metrics["bytes"]+=len(data)
        return self.cache[path].get(key)

    def get_node(self,node_id):
        return self._get("nodes",node_id)

    def search(self,term,limit=50):
        if type(limit) is not int or limit<1:
            raise ValueError("invalid search budget")
        words=sorted(_words(term))
        if not words:
            return {"ids":[],"truncated":False,"stale":False}
        postings=[set(self._get("keywords",word) or []) for word in words]
        ids=sorted(set.intersection(*postings))
        return {"ids":ids[:limit],"truncated":len(ids)>limit,"stale":False}

    def traverse(self,node_id,depth=1,max_nodes=100,max_edges=1000):
        if any(type(v) is not int for v in (depth,max_nodes,max_edges)) or depth<0 or max_nodes<1 or max_edges<1:
            raise ValueError("invalid traversal budget")
        start=self.get_node(node_id)
        if start is None:
            raise ValueError("unknown starting node")
        nodes={node_id:start}
        edges={}
        queue=deque([(node_id,0)])
        truncated=False
        while queue:
            current,level=queue.popleft()
            if level>=depth:
                continue
            links=self._get("adjacency",current)
            if not isinstance(links,list):
                raise ValueError("missing adjacency entry")
            for key in links:
                if key in edges:
                    continue
                if len(edges)>=max_edges:
                    truncated=True
                    break
                e=self._get("edges",key)
                if e is None or current not in (e["from"],e["to"]):
                    raise ValueError("missing or invalid edge")
                other=e["to"] if e["from"]==current else e["from"]
                if other not in nodes:
                    if len(nodes)>=max_nodes:
                        truncated=True
                        continue
                    n=self.get_node(other)
                    if n is None:
                        raise ValueError("missing linked node")
                    nodes[other]=n
                    queue.append((other,level+1))
                edges[key]=e
        return {"nodes":[nodes[k] for k in sorted(nodes)],"edges":[edges[k] for k in sorted(edges)],
                "truncated":truncated,"stale":False}
