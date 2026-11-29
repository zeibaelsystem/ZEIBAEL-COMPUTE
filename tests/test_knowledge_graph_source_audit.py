import unittest
from scripts.knowledge_graph_source_audit import audit_sources, diff_inventory

class SourceAuditTests(unittest.TestCase):
    def test_exact_paths_and_ast(self):
        files={"cfg/a.json":'{"a":"../pkg/b.py","x":"missing.json"}',
               "pkg/a.py":"from . import b\n# import fake",
               "pkg/b.py":"def helper(): pass",
               "web/a.mjs":"import './b.mjs';\n// import './fake.mjs'",
               "web/b.mjs":"export const x=1;"}
        r=audit_sources(files)
        self.assertEqual(r["coverage"]["json"],{"total":1,"parsed":1,"failed":0})
        self.assertEqual(r["coverage"]["python"],{"total":2,"parsed":2,"failed":0})
        self.assertEqual(r["coverage"]["javascript"],{"total":2,"parsed":2,"failed":0})
        self.assertEqual({(e["source"],e["target"]) for e in r["references"]},{("cfg/a.json","pkg/b.py"),("pkg/a.py","pkg/b.py"),("web/a.mjs","web/b.mjs")})
        self.assertEqual(r,audit_sources(dict(reversed(list(files.items())))))
    def test_failed_and_unsupported(self):
        r=audit_sources({"bad.json":"{","bad.py":"def","x.sh":"echo hi","good.json":"{}"})
        self.assertEqual(r["coverage"]["json"]["failed"],1)
        self.assertEqual(r["coverage"]["python"]["failed"],1)
        self.assertEqual(r["unsupported"],["x.sh"])
        self.assertEqual(len(r["errors"]),2)
    def test_inventory_diff(self):
        self.assertEqual(diff_inventory({"a":"1","b":"2"},{"a":"3","c":"4"}),{"added":["c"],"changed":["a"],"removed":["b"],"unchanged":[]})
        self.assertEqual(diff_inventory({"a":"1"},{"a":"1"})["unchanged"],["a"])

if __name__=="__main__": unittest.main()
