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


class IncrementalAuditTests(unittest.TestCase):
    def incremental(self, old, new, prior, contents, reads, **kwargs):
        from scripts import knowledge_graph_source_audit as audit
        self.assertTrue(hasattr(audit, "audit_incremental"), "incremental audit behavior is absent")
        def read(path, blob):
            reads.append(path)
            self.assertEqual(new[path], blob)
            return contents[path]
        return audit.audit_incremental(old, new, prior, read, **kwargs)

    def test_changed_source_only_matches_full_audit(self):
        old_files={"cfg/a.json":'{"x":"pkg/b.py"}',"pkg/b.py":"x=1","pkg/c.py":"import pkg.b"}
        new_files={**old_files,"pkg/c.py":"x=2"}
        old={p:p+"-old" for p in old_files}
        new={**old,"pkg/c.py":"new"}
        reads=[]
        result=self.incremental(old,new,audit_sources(old_files),new_files,reads,complete=True)
        self.assertEqual(result["audit"],audit_sources(new_files))
        self.assertEqual(reads,["pkg/c.py"])

    def test_path_addition_rechecks_previously_unresolved_and_ambiguous(self):
        old_files={"cfg/a.json":'{"x":"pkg/b.py"}',"pkg/b.py":"x=1","cfg/other.json":'{"x":"missing.py"}'}
        new_files={**old_files,"cfg/pkg/b.py":"x=2","missing.py":"x=3"}
        old={p:p+"-old" for p in old_files}
        new={p:old.get(p,p+"-new") for p in new_files}
        reads=[]
        result=self.incremental(old,new,audit_sources(old_files),new_files,reads,complete=True)
        self.assertEqual(result["audit"],audit_sources(new_files))
        self.assertEqual(set(reads),set(new_files))

    def test_target_blob_change_refreshes_reference_receipt_without_rescanning_source(self):
        files={"a.py":"import b","b.py":"x=1","c.py":"x=3"}
        old={p:p+"-old" for p in files}
        new={**old,"b.py":"new"}
        changed={**files,"b.py":"x=2"}
        reads=[]
        result=self.incremental(old,new,audit_sources(files),changed,reads,complete=True)
        self.assertEqual(result["audit"],audit_sources(changed))
        self.assertEqual(reads,["b.py"])
        self.assertEqual(result["refresh_target_evidence"],[{"source":"a.py","target":"b.py"}])

    def test_noop_and_incomplete_inputs(self):
        files={"a.py":"import b","b.py":"x=1","bad.json":"{","note.txt":"x"}
        old={p:p+"-old" for p in files}
        reads=[]
        prior=audit_sources(files)
        result=self.incremental(old,old,prior,files,reads,complete=True)
        self.assertEqual(result["audit"],prior)
        self.assertEqual(reads,[])
        with self.assertRaises(ValueError):
            self.incremental(old,old,prior,files,reads,complete=False)
        with self.assertRaises(ValueError):
            self.incremental(old,old,{**prior,"references":[{"source":"missing.py","target":"b.py"}]},files,reads,complete=True)

    def test_deleted_target_rechecks_sources_and_preserves_errors(self):
        files={"a.py":"import b","b.py":"x=1","bad.json":"{","note.txt":"x"}
        new_files={p:v for p,v in files.items() if p!="b.py"}
        old={p:p+"-old" for p in files}
        new={p:old[p] for p in new_files}
        reads=[]
        result=self.incremental(old,new,audit_sources(files),new_files,reads,complete=True)
        self.assertEqual(result["audit"],audit_sources(new_files))
        self.assertEqual(reads,["a.py","bad.json"])

if __name__=="__main__": unittest.main()
