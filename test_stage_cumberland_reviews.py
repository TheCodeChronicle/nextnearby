import unittest
from datetime import datetime, timezone
from stage_cumberland_reviews import stage
class StageTests(unittest.TestCase):
    def test_duplicate_cases_and_source_codes(self):
        def fetch(url,p):
            if p.get("returnIdsOnly"):
                self.assertIn("DATE_ASGN >=",p["where"])
                return {"objectIds":[1,2]}
            return {"features":[{"attributes":{"OBJECTID":i,"CASE_NO":"CASE-A","NAME":"Example","JURISDICTION":"County","STATUS":"F "}} for i in (1,2)]}
        r=stage({"id":"test","layer":"https://example.invalid"},datetime(2026,12,15,tzinfo=timezone.utc),fetch=fetch)
        self.assertEqual(r["record_count"],2)
        self.assertEqual(r["flags"]["repeated_case_number"],2)
        self.assertFalse(r["publication_allowed"])
        self.assertTrue(all(x["stage"]=="unverified" for x in r["records"]))
    def test_incomplete_batch(self):
        def fetch(u,p): return {"objectIds":[1]} if p.get("returnIdsOnly") else {"features":[]}
        with self.assertRaises(ValueError):
            stage({"id":"test","layer":"https://example.invalid"},datetime.now(timezone.utc),fetch=fetch)
if __name__=="__main__":
    unittest.main()
