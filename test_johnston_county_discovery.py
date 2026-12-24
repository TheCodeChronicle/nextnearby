import unittest
from johnston_county_discovery import inspect,fetch,PATHS
class CountyDiscoveryTests(unittest.TestCase):
    def test_allowlist(self):
        with self.assertRaises(ValueError):
            fetch("TAX/ParcelMap/MapServer")
    def test_metadata_only(self):
        rows=inspect(lambda p:{"name":"Test","fields":[{"name":"OBJECTID","type":"esriFieldTypeOID","domain":{"private":"not retained"}}]})
        self.assertEqual(len(rows),len(PATHS))
        self.assertTrue(all(not r["publication_allowed"] for r in rows))
        self.assertNotIn("domain",rows[0]["fields"][0])
    def test_failed_source_visible(self):
        def fail(path):
            raise TimeoutError()
        self.assertTrue(all(r["status"]=="failed" for r in inspect(fail)))
