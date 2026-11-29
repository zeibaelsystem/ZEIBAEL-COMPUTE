"""Deterministic sharded retrieval contracts, synthetic only."""
import json
import unittest
from scripts.knowledge_graph_core import stable_id, validate_graph
from scripts.knowledge_graph_index import build_snapshot, GraphReader, changed_paths

REV={"fixture.json":"a"*40}
def ev(i):
    return [{"source":"example/public","path":"fixture.json","revision":"a"*40,"selector":"/"+str(i)}]
def graph(count=5, label_override=None):
    nodes=[{"id":stable_id("entity",str(i)),"kind":"entity","key":str(i),
            "label":label_override if i==0 and label_override else "item "+str(i),
            "observation":"declared","evidence":ev(i)} for i in range(count)]
    edges=[{"from":nodes[i]["id"],"to":nodes[(i+1)%count]["id"],"relation":"requires","status":"candidate","evidence":ev(i)} for i in range(count)]
    return validate_graph(nodes,edges)

class GraphIndexTests(unittest.TestCase):
    def test_reproducible_and_incremental(self):
        g=graph(100)
        a=build_snapshot(g,REV)
        b=build_snapshot(dict(g,nodes=list(reversed(g["nodes"])),edges=list(reversed(g["edges"]))),REV)
        self.assertEqual(a,b)
        self.assertEqual(changed_paths(a,b),[])
        c=build_snapshot(graph(100,"updated label"),REV)
        changed=changed_paths(a,c)
        self.assertIn("manifest.json",changed)
        self.assertLess(len(changed),len(a))
        self.assertTrue(any(x.startswith("nodes/") for x in changed))
        self.assertFalse(any(x.startswith("edges/") for x in changed))

    def test_lookup_traverse_and_budget(self):
        files=build_snapshot(graph(12),REV)
        reader=GraphReader(files["manifest.json"],files.__getitem__,REV)
        hits=reader.search("item",limit=3)
        self.assertEqual(len(hits["ids"]),3)
        self.assertTrue(hits["truncated"])
        result=reader.traverse("entity:0",depth=1,max_nodes=12)
        self.assertEqual({n["id"] for n in result["nodes"]},{"entity:0","entity:1","entity:11"})
        self.assertEqual(len(result["edges"]),2)
        self.assertTrue(all(e["evidence"] for e in result["edges"]))
        result=reader.traverse("entity:0",depth=12,max_nodes=4)
        self.assertEqual(len(result["nodes"]),4)
        self.assertTrue(result["truncated"])
        self.assertGreater(reader.metrics["reads"],0)
        self.assertGreater(reader.metrics["bytes"],0)

    def test_stale_and_corrupt_fail_closed(self):
        files=build_snapshot(graph(),REV)
        with self.assertRaises(ValueError): GraphReader(files["manifest.json"],files.__getitem__,{"fixture.json":"b"*40})
        manifest=json.loads(files["manifest.json"])
        path=next(iter(manifest["shards"]["nodes"].values()))["path"]
        damaged=dict(files);damaged[path]=b"{}"
        r=GraphReader(damaged["manifest.json"],damaged.__getitem__,REV)
        with self.assertRaises(ValueError):
            for n in graph()["nodes"]: r.get_node(n["id"])
        missing=dict(files);del missing[path]
        r=GraphReader(missing["manifest.json"],missing.__getitem__,REV)
        with self.assertRaises(ValueError):
            for n in graph()["nodes"]: r.get_node(n["id"])

    def test_size_limit_and_partial_source(self):
        files=build_snapshot(graph(120),REV,target_bytes=2048,max_bytes=8192)
        self.assertTrue(all(len(v)<=8192 for k,v in files.items() if k!="manifest.json"))
        with self.assertRaises(ValueError): build_snapshot(graph(),{})
        with self.assertRaises(ValueError): build_snapshot(graph(5,"x"*10000),REV,target_bytes=512,max_bytes=1024)

    def test_invalid_graph_rejected(self):
        g=graph()
        g["nodes"]=g["nodes"][:-1]
        with self.assertRaises(ValueError): build_snapshot(g,REV)

if __name__=="__main__": unittest.main()
