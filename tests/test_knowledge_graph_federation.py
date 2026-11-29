import unittest
from scripts.knowledge_graph_federation import Federation, project_json_paths, project_python_imports, project_memory, render_html

def node(id, **kw):
    return {"id": id, "kind":"file", "label":id, **kw}

def edge(a,b,rel="references",status="observed"):
    return {"from":a,"to":b,"relation":rel,"status":status,"evidence":[{"path":"a","revision":"a"*40}]}

class FederationTests(unittest.TestCase):
    def test_union_bridge_and_cycle(self):
        g=Federation([{"nodes":[node("a"),node("b")],"edges":[edge("a","b","uses","candidate")]},
                      {"nodes":[node("c"),node("b")],"edges":[edge("b","c"),edge("c","a")]}])
        self.assertEqual(len(g.search("a")["ids"]),1)
        r=g.traverse("a",depth=4,max_nodes=3,max_edges=3)
        self.assertEqual(len(r["nodes"]),3)
        self.assertEqual(len(r["edges"]),3)
        self.assertIn("candidate",[e["status"] for e in r["edges"]])
        self.assertFalse(r["truncated"])
    def test_conflict_or_missing_endpoint(self):
        with self.assertRaises(ValueError): Federation([{"nodes":[node("a"),node("a",label="other")],"edges":[]}])
        with self.assertRaises(ValueError): Federation([{"nodes":[node("a")],"edges":[edge("a","b")]}])
        with self.assertRaises(ValueError): Federation([{"nodes":[node("a"),node("b")],"edges":[edge("a","b",status="verified")]}])
    def test_budgets_and_evidence(self):
        g=Federation([{"nodes":[node("a"),node("b"),node("c")],"edges":[edge("a","b"),edge("a","c")]}])
        r=g.traverse("a",max_nodes=2)
        self.assertTrue(r["truncated"])
        self.assertEqual(len(r["nodes"]),2)
        self.assertEqual(len(r["edges"]),1)
        with self.assertRaises(ValueError): g.traverse("a",max_nodes=0)
    def test_json_exact_paths_only(self):
        files={"cfg/a.json","cfg/b.json","other/b.json","src/a.py"}
        result=project_json_paths({"a":"b.json","x":"../src/a.py","external":"https://example.invalid/src/a.py","bad":"missing.py"},"cfg/a.json",files)
        self.assertEqual([(x["pointer"],x["target"]) for x in result],[("/a","cfg/b.json"),("/x","src/a.py")])
    def test_python_ast_imports(self):
        files={"pkg/a.py","pkg/b.py","pkg/__init__.py"}
        result=project_python_imports("from . import b\n# import nonexistent\nimport pkg.b\n","pkg/a.py",files)
        self.assertEqual({x["target"] for x in result},{"pkg/b.py"})
        self.assertEqual({x["line"] for x in result},{1,3})
    def test_memory_requires_explicit_approval(self):
        row={"id":"d1","summary":"A durable decision","kind":"decision","approved":True,"source":"receipt-1","visibility":"private","links":["a"]}
        result=project_memory([row],{"a"})
        self.assertEqual(result["nodes"][0]["id"],"memory:d1")
        self.assertEqual(result["edges"][0]["to"],"a")
        for change in ({"approved":False},{"visibility":"public"},{"links":["unknown"]},{"source":""}):
            with self.assertRaises(ValueError): project_memory([{**row,**change}],{"a"})
    def test_dashboard_escapes_untrusted_data(self):
        html=render_html({"nodes":[node("a",label="</script><script>alert(1)</script>")],"edges":[]})
        self.assertNotIn("</script><script>alert(1)</script>",html)
        self.assertNotIn("https://",html)
        self.assertIn("graph-data",html)

if __name__=="__main__": unittest.main()
