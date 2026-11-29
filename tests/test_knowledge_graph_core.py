"""Public synthetic graph contracts; never load private sources."""
import unittest

from scripts.knowledge_graph_core import stable_id, normalize_skill_uri, canonical_bytes, validate_graph

def evidence(selector="/0"):
    return {"source":"example/public-fixture","path":"fixture.json","revision":"a"*40,"selector":selector}

def node(key, **kwargs):
    return {"id":stable_id("entity",key),"kind":"entity","key":key,"label":key,
            "observation":"declared","evidence":[evidence()],**kwargs}

def edge(a,b,**kwargs):
    return {"from":a["id"],"to":b["id"],"relation":"depends_on",
            "status":"candidate","evidence":[evidence()],**kwargs}

class GraphCoreTests(unittest.TestCase):
    def test_stable_typed_ids(self):
        self.assertEqual(stable_id("tool","a/b:c"),"tool:a%2Fb%3Ac")
        self.assertNotEqual(stable_id("tool","x"),stable_id("provider","x"))
        self.assertNotEqual(stable_id("tool","a%2Fb"),stable_id("tool","a/b"))
        with self.assertRaises(ValueError): stable_id("bad:kind","x")

    def test_exact_uri_suffix(self):
        self.assertEqual(normalize_skill_uri("skills://plugins/example/one/skill.md"),"skills://plugins/example/one")
        self.assertEqual(normalize_skill_uri("skill://opaque/skill.md"),"skill://opaque/skill.md")
        self.assertEqual(normalize_skill_uri("skills://plugins/example/one/skill.md/other"),"skills://plugins/example/one/skill.md/other")

    def test_duplicate_evidence_and_stable_order(self):
        a,b=node("a"),node("b")
        e=edge(a,b)
        e2=edge(a,b,evidence=[evidence("/1")])
        result=validate_graph([a,b,a],[e,e2,e])
        self.assertEqual(len(result["nodes"]),2)
        self.assertEqual(len(result["edges"]),1)
        self.assertEqual(len(result["edges"][0]["evidence"]),2)
        self.assertEqual(result["edges"][0]["status"],"candidate")
        self.assertEqual(canonical_bytes(result),canonical_bytes(validate_graph([b,a],[e2,e])))

    def test_conflicts_rejected(self):
        a,b=node("a"),node("b")
        with self.assertRaises(ValueError): validate_graph([a,node("a",label="other")],[])
        with self.assertRaises(ValueError): validate_graph([a,b],[edge(a,b),edge(a,b,status="declared")])
        with self.assertRaises(ValueError): validate_graph([node("a",id="bad")],[])

    def test_bad_evidence_and_endpoint(self):
        a,b=node("a"),node("b")
        for invalid in [[],[{}],[evidence()|{"path":"../secret"}],[evidence()|{"revision":"main"}]]:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError): validate_graph([node("a",evidence=invalid)],[])
        with self.assertRaises(ValueError): validate_graph([a],[edge(a,b)])
        with self.assertRaises(ValueError): validate_graph([a,b],[edge(a,b,evidence=[])])

    def test_cycles_and_isolates_allowed(self):
        a,b,c=node("a"),node("b"),node("c")
        result=validate_graph([a,b,c],[edge(a,b),edge(b,a)])
        self.assertEqual(result["isolated_ids"],[c["id"]])
        self.assertEqual(len(result["edges"]),2)

    def test_verified_not_implied(self):
        a,b=node("a"),node("b")
        with self.assertRaises(ValueError): validate_graph([a,b],[edge(a,b,status="verified")])
        self.assertEqual(validate_graph([a,b],[edge(a,b)])["edges"][0]["status"],"candidate")

if __name__=="__main__": unittest.main()
