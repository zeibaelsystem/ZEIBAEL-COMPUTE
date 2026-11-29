"""Generic in-memory federation of authorized, already validated graph shards.

No network, credentials, external services, permission grants or persistence.
The caller must verify manifests, source revisions and blob integrity before use.
"""
import ast
from collections import defaultdict, deque
import json
import posixpath
import re
from scripts.knowledge_graph_core import canonical_bytes

STATUSES={"declared","observed","candidate"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def clone(value):
    return json.loads(canonical_bytes(value))

class Federation:
    def __init__(self, shards):
        self.nodes={}
        self.edges={}
        self.adjacency=defaultdict(set)
        shards=list(shards)
        for shard in shards:
            require(isinstance(shard,dict) and isinstance(shard.get("nodes"),list) and isinstance(shard.get("edges"),list),"invalid shard")
            for n in shard["nodes"]:
                require(isinstance(n,dict) and isinstance(n.get("id"),str) and n["id"].strip() and isinstance(n.get("kind"),str),"invalid node")
                key=n["id"]
                require(key not in self.nodes or self.nodes[key]==n,"conflicting node: "+key)
                self.nodes[key]=clone(n)
        for shard in shards:
            for e in shard["edges"]:
                require(isinstance(e,dict) and all(isinstance(e.get(k),str) and e[k] for k in ("from","to","relation")),"invalid edge")
                require(e["from"] in self.nodes and e["to"] in self.nodes,"missing endpoint")
                require(e.get("status") in STATUSES,"unsupported status")
                require(isinstance(e.get("evidence"),(list,dict)) and e["evidence"],"missing evidence")
                evidence=e["evidence"] if isinstance(e["evidence"],list) else [e["evidence"]]
                require(all(isinstance(v,dict) and v for v in evidence),"invalid evidence")
                key=(e["from"],e["relation"],e["to"])
                record=clone(e)
                record["evidence"]=[]
                if key in self.edges:
                    old=self.edges[key]
                    require({k:v for k,v in old.items() if k!="evidence"}=={k:v for k,v in record.items() if k!="evidence"},"conflicting edge")
                    evidence=old["evidence"]+evidence
                record["evidence"]=[json.loads(v) for v in sorted({canonical_bytes(x) for x in evidence})]
                self.edges[key]=record
                self.adjacency[e["from"]].add(key)
                self.adjacency[e["to"]].add(key)

    def search(self,term,limit=50):
        require(isinstance(term,str) and type(limit) is int and limit>0,"invalid search")
        words=term.casefold().split()
        hits=[]
        if words:
            for key,n in sorted(self.nodes.items()):
                hay=" ".join(str(n.get(k,"")) for k in ("id","label","name","kind","path","key")).casefold()
                if all(w in hay for w in words):
                    hits.append(key)
        return {"ids":hits[:limit],"truncated":len(hits)>limit}

    def traverse(self,start,depth=1,max_nodes=100,max_edges=1000):
        require(start in self.nodes,"unknown start")
        require(all(type(x) is int for x in (depth,max_nodes,max_edges)) and depth>=0 and max_nodes>0 and max_edges>0,"invalid budget")
        seen={start}
        selected=set()
        queue=deque([(start,0)])
        truncated=False
        while queue:
            current,level=queue.popleft()
            if level>=depth:
                continue
            for key in sorted(self.adjacency[current]):
                if key in selected:
                    continue
                if len(selected)>=max_edges:
                    truncated=True
                    continue
                other=key[2] if key[0]==current else key[0]
                if other not in seen:
                    if len(seen)>=max_nodes:
                        truncated=True
                        continue
                    seen.add(other)
                    queue.append((other,level+1))
                selected.add(key)
        return {"nodes":[clone(self.nodes[k]) for k in sorted(seen)],
                "edges":[clone(self.edges[k]) for k in sorted(selected)],"truncated":truncated}

def _valid_relative(path):
    return isinstance(path,str) and path and not path.startswith("/") and "\\" not in path and not (path==".." or path.startswith("../"))

def project_json_paths(value,source_path,files):
    """Exact path mentions only; ambiguous root/relative paths are not linked."""
    require(_valid_relative(source_path),"invalid source path")
    files=set(files)
    out=[]
    def visit(v,pointer):
        if isinstance(v,str) and len(v)<=400 and re.fullmatch(r"(?:\.{1,2}/)?[A-Za-z0-9_.@/-]+\.[A-Za-z0-9]+",v):
            candidates={posixpath.normpath(v),posixpath.normpath(posixpath.join(posixpath.dirname(source_path),v))}
            found=sorted(p for p in candidates if _valid_relative(p) and p in files and p!=source_path)
            if len(found)==1:
                out.append({"pointer":pointer,"target":found[0],"literal":v})
        elif isinstance(v,list):
            for i,item in enumerate(v):
                visit(item,pointer+"/"+str(i))
        elif isinstance(v,dict):
            for k,item in sorted(v.items()):
                visit(item,pointer+"/"+k.replace("~","~0").replace("/","~1"))
    visit(value,"")
    return out

def project_python_imports(text,source_path,files):
    """AST-based explicit imports; no module execution or inferred calls."""
    require(_valid_relative(source_path),"invalid source path")
    files=set(files)
    out=[]
    def add(module,line):
        base=module.replace(".","/")
        candidates=[p for p in (base+".py",base+"/__init__.py") if p in files and p!=source_path]
        if len(candidates)==1:
            out.append({"line":line,"target":candidates[0],"module":module})
    for n in ast.walk(ast.parse(text)):
        if isinstance(n,ast.Import):
            for a in n.names:
                add(a.name,n.lineno)
        elif isinstance(n,ast.ImportFrom):
            parent=source_path.split("/")[:-1]
            if n.level:
                if n.level>len(parent):
                    continue
                prefix=parent[:len(parent)-n.level+1]
                base=".".join(prefix+([n.module] if n.module else []))
            else:
                base=n.module or ""
            for a in n.names:
                if a.name!="*":
                    add(".".join(filter(None,(base,a.name))),n.lineno)
            if base and n.module:
                add(base,n.lineno)
    return sorted({(x["line"],x["target"]):x for x in out}.values(),key=lambda x:(x["line"],x["target"]))

def project_memory(rows,existing_ids):
    """Admit explicitly approved private summaries only, never raw chat export."""
    known=set(existing_ids)
    nodes=[]
    edges=[]
    seen=set()
    for row in rows:
        require(isinstance(row,dict) and row.get("approved") is True and row.get("visibility")=="private","memory not approved/private")
        require(row.get("kind") in {"decision","episode","receipt","failure","correction","supersession"},"invalid memory kind")
        require(all(isinstance(row.get(k),str) and row[k].strip() for k in ("id","summary","source")),"missing memory provenance")
        require(len(row["summary"])<=2000 and len(row["source"])<=512,"memory size limit")
        require(isinstance(row.get("links"),list) and all(isinstance(x,str) and x in known for x in row["links"]),"unknown memory link")
        ident="memory:"+row["id"]
        require(ident not in seen and ident not in known,"duplicate memory")
        seen.add(ident)
        nodes.append({"id":ident,"kind":"memory_"+row["kind"],"label":row["summary"],"source":row["source"],"visibility":"private"})
        for link in sorted(set(row["links"])):
            edges.append({"from":ident,"to":link,"relation":"references_approved_record","status":"declared","evidence":[{"source":row["source"],"approved":True}]})
    return {"nodes":nodes,"edges":edges}

def render_html(graph):
    """Offline viewer; serialize untrusted graph data safely, no external calls."""
    g=Federation([graph])
    payload=json.dumps({"nodes":list(g.nodes.values()),"edges":list(g.edges.values())},ensure_ascii=True,separators=(",",":")).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Private graph explorer</title>
<style>body{font:16px system-ui;max-width:900px;margin:auto;padding:16px}input{width:95%;padding:12px}button{display:block;margin:5px;padding:8px;max-width:95%;overflow-wrap:anywhere}pre{white-space:pre-wrap;overflow-wrap:anywhere}.dim{color:#666}</style>
<h1>Graph explorer</h1><p id="counts"></p><label>Find nodes <input id="q"></label><div id="results"></div><h2>Selected node and connected edges</h2><pre id="detail"></pre>
<script id="graph-data" type="application/json">"""+payload+"""</script><script>
const graph=JSON.parse(document.getElementById('graph-data').textContent);
const nodes=new Map(graph.nodes.map(n=>[n.id,n]));
const adj=new Map();for(const e of graph.edges){for(const k of new Set([e.from,e.to])){if(!adj.has(k))adj.set(k,[]);adj.get(k).push(e)}}
const q=document.getElementById('q'),results=document.getElementById('results'),detail=document.getElementById('detail');
document.getElementById('counts').textContent=graph.nodes.length+' nodes, '+graph.edges.length+' edges';
function show(id){const n=nodes.get(id),edges=adj.get(id)||[];detail.textContent=JSON.stringify({node:n,edges:edges.slice(0,100),truncated:edges.length>100},null,2);for(const e of edges.slice(0,30)){const k=e.from===id?e.to:e.from;const b=document.createElement('button');b.textContent=e.relation+' — '+k;b.onclick=()=>show(k);results.appendChild(b)}}
function search(){results.replaceChildren();const words=q.value.toLowerCase().trim().split(/ +/);let matches=graph.nodes.filter(n=>words.every(w=>[n.id,n.label,n.name,n.kind,n.path].join(' ').toLowerCase().includes(w)));for(const n of matches.slice(0,60)){const b=document.createElement('button');b.textContent=n.label||n.name||n.id;b.onclick=()=>{search();show(n.id)};results.appendChild(b)}if(matches.length>60){const p=document.createElement('p');p.textContent='Showing 60 of '+matches.length;results.appendChild(p)}}q.oninput=search;search();
</script></html>"""
