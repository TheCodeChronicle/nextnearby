import unittest
from probe_expansion_apis import probe

class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.source={"id":"test","layer":"https://example.invalid/layer","fields":["Name"]}
    def test_success(self):
        def fetch(url,params):
            if not url.endswith("/query"): return {"fields":[{"name":"Name"}]}
            if params.get("returnCountOnly"): return {"count":20}
            return {"features":[{"attributes":{"Name":"Example"}}]}
        r=probe(self.source,fetch)
        self.assertEqual(r["record_count"],20)
        self.assertFalse(r["publication_allowed"])
    def test_missing_fields(self):
        with self.assertRaises(ValueError):
            probe(self.source,lambda u,p:{"fields":[]})
    def test_empty_sample_rejected(self):
        def fetch(u,p):
            if not u.endswith("/query"): return {"fields":[{"name":"Name"}]}
            return {"count":1} if p.get("returnCountOnly") else {"features":[]}
        with self.assertRaises(ValueError): probe(self.source,fetch)
if __name__=="__main__":
    unittest.main()
