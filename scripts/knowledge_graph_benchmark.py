"""Public-only deterministic synthetic graph benchmark. No source input."""
from time import perf_counter
from statistics import median, quantiles
import json
from scripts.knowledge_graph_core import stable_id, validate_graph
from scripts.knowledge_graph_index import build_snapshot, GraphReader, changed_paths

def main():
    n=10000
    rev={"synthetic.json":"a"*40}
    def ev(i):
        return [{"source":"example/public-fixture","path":"synthetic.json","revision":"a"*40,"selector":"/"+str(i)}]
    nodes=[{"id":stable_id("entity",f"item{i:05}"),"kind":"entity","key":f"item{i:05}",
            "label":f"item{i:05}","observation":"declared","evidence":ev(i)} for i in range(n)]
    edges=[{"from":nodes[i]["id"],"to":nodes[(i+offset)%n]["id"],"relation":"requires",
            "status":"candidate","evidence":ev(i)} for i in range(n) for offset in (1,7,31,127,509)]
    start=perf_counter()
    graph=validate_graph(nodes,edges)
    files=build_snapshot(graph,rev)
    build=perf_counter()-start
    full_bytes=sum(map(len,files.values()))
    assert json.loads(files["manifest.json"])["counts"]=={"nodes":n,"edges":50000,"isolates":0}
    times=[]; reads=[]; sizes=[]
    for i in range(30):
        reader=GraphReader(files["manifest.json"],files.__getitem__,rev)
        t=perf_counter()
        key=f"item{(i*337)%n:05}"
        hit=reader.search(key)
        assert hit["ids"]==[stable_id("entity",key)]
        result=reader.traverse(hit["ids"][0],depth=1)
        assert len(result["nodes"])==11 and len(result["edges"])==10 and not result["truncated"]
        times.append((perf_counter()-t)*1000)
        reads.append(reader.metrics["reads"]);sizes.append(reader.metrics["bytes"])
    assert max(sizes)<full_bytes
    same=build_snapshot(graph,rev)
    assert changed_paths(files,same)==[]
    modified=dict(graph,nodes=[dict(graph["nodes"][0],label="renamed unique label")]+graph["nodes"][1:])
    changed=build_snapshot(modified,rev)
    diff=changed_paths(files,changed)
    assert len(diff)<len(files) and not any(p.startswith("edges/") for p in diff)
    report={"nodes":n,"edges":len(edges),"build_seconds":round(build,4),"snapshot_bytes":full_bytes,
            "files":len(files),"max_shard_bytes":max(len(v) for k,v in files.items() if k!="manifest.json"),
            "queries":len(times),"query_ms_p50":round(median(times),4),
            "query_ms_p95":round(quantiles(times,n=100,method="inclusive")[94],4),
            "median_shard_reads":median(reads),"median_query_bytes":median(sizes),
            "noop_changed_files":0,"single_label_changed_files":len(diff),
            "single_label_changed_bytes":sum(len(changed.get(p,b"")) for p in diff),
            "scope":"in-memory synthetic files, not network or MCP latency"}
    print("KNOWLEDGE_GRAPH_BENCHMARK="+json.dumps(report,sort_keys=True))

if __name__=="__main__": main()
