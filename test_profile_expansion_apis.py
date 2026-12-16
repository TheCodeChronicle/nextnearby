import unittest
from profile_expansion_apis import profile
class ProfileTests(unittest.TestCase):
    def test_counts(self):
        def fetch(u,p):
            if not u.endswith("/query"): return {"objectIdField":"OID","fields":[{"name":"OID"},{"name":"JURISDICTION"},{"name":"DATE_ASGN"}]}
            if p.get("returnIdsOnly"): return {"objectIds":[1,2]}
            return {"features":[{"attributes":{"OID":1,"JURISDICTION":"A","DATE_ASGN":0}},{"attributes":{"OID":2,"JURISDICTION":None,"DATE_ASGN":None}}]}
        r=profile({"id":"test","layer":"https://example.invalid"},fetch)
        self.assertEqual(r["profiled"],2)
        self.assertEqual(r["distribution"]["JURISDICTION"],{"A":1,"(missing)":1})
        self.assertEqual(r["distribution"]["DATE_ASGN"]["1970-01"],1)
        self.assertFalse(r["publication_allowed"])
    def test_incomplete_batch(self):
        def fetch(u,p):
            if not u.endswith("/query"): return {"objectIdField":"OID","fields":[{"name":"OID"}]}
            if p.get("returnIdsOnly"): return {"objectIds":[1]}
            return {"features":[]}
        with self.assertRaises(ValueError): profile({"id":"test","layer":"https://example.invalid"},fetch)
if __name__=="__main__":
    unittest.main()
