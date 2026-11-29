"""Synthetic exact-ID locator reader contracts; no private data."""
import hashlib
import json
import unittest

def fixture():
    ident="entity:alpha"
    bucket=hashlib.sha256(ident.encode()).hexdigest()[0]
    path="locator/"+bucket+".json"
    data=json.dumps({ident:{"kind":"entity","label":"alpha","degree":1,"locations":[0]}},sort_keys=True).encode()
    shard=json.dumps({"nodes":[{"id":ident}],"edges":[{"from":ident,"relation":"references","to":"entity:beta"}]}).encode()
    manifest={"schema_version":1,"hash":"SHA-256 UTF-8 exact node ID first hex digit","source_table":[{"path":"source/a.json","sha256":hashlib.sha256(shard).hexdigest()}],"counts":{"nodes":1,"source_shards":1},"shards":[{"path":path,"count":1,"sha256":hashlib.sha256(data).hexdigest()}]}
    return ident,manifest,{path:data,"source/a.json":shard}

class LocatorTests(unittest.TestCase):
    def reader(self,manifest,files):
        from scripts.knowledge_graph_locator import LocatorReader
        return LocatorReader(manifest,files.__getitem__)
    def test_exact_lookup_and_verified_sources(self):
        ident,m,files=fixture()
        r=self.reader(m,files)
        row=r.lookup(ident)
        self.assertEqual(row["degree"],1)
        self.assertEqual(r.lookup(ident.upper()),None)
        self.assertEqual(r.read_sources(ident)[0]["data"]["nodes"][0]["id"],ident)
    def test_corrupt_bucket_fails(self):
        ident,m,files=fixture()
        files[m["shards"][0]["path"]]=b"{}"
        with self.assertRaises(ValueError): self.reader(m,files).lookup(ident)
    def test_source_integrity_and_bound(self):
        ident,m,files=fixture()
        r=self.reader(m,files)
        with self.assertRaises(ValueError): r.read_sources(ident,max_sources=0)
        files["source/a.json"]=b"{}"
        with self.assertRaises(ValueError): r.read_sources(ident)
    def test_invalid_location_rejected(self):
        ident,m,files=fixture()
        p=m["shards"][0]["path"]
        files[p]=json.dumps({ident:{"kind":"entity","label":"alpha","degree":1,"locations":[9]}}).encode()
        m["shards"][0]["sha256"]=hashlib.sha256(files[p]).hexdigest()
        with self.assertRaises(ValueError): self.reader(m,files).lookup(ident)
    def test_git_blob_identity(self):
        ident,m,files=fixture()
        data=files["source/a.json"]
        m["source_table"][0]={"path":"source/a.json","blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()}
        self.assertEqual(self.reader(m,files).read_sources(ident)[0]["data"]["nodes"][0]["id"],ident)

if __name__=="__main__": unittest.main()
