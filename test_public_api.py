import unittest
from datetime import date
import public_api

class PublicApiTests(unittest.TestCase):
    def test_commercial_filter_and_status(self):
        def fetch(url):
            if "/query?" not in url:
                return {"fields":[{"name":n} for n in public_api.FIELDS.split(",")]}
            return {"features":[{"attributes":{"OBJECTID":1,"PROJ_NAME":"Example grocery","PROJ_DES":"Retail","STATUS":"Approved"}},{"attributes":{"OBJECTID":2,"PROJ_NAME":"Example homes","PROJ_DES":"Residential subdivision","STATUS":"Approved"}}]}
        rows=public_api.fetch_projects(fetch)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["status"],"approved")
    def test_preserve_curated(self):
        prev={"example grocery":{"name":"Example grocery","status":"approved"}}
        current=[{"name":"Example grocery","status":"completed"}]
        merged,_=public_api.merge_preserving(prev,current,date(2026,12,15))
        self.assertEqual(merged,prev)
    def test_failed_schema(self):
        with self.assertRaises(RuntimeError):
            public_api.fetch_projects(lambda url: {})
