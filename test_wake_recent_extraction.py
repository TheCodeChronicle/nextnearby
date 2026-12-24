import unittest
from datetime import datetime, timezone
from wake_recent_extraction import extract

class ExtractionTests(unittest.TestCase):
    def test_counts_and_duplicate_case_ids(self):
        fields=["OBJECTID","APPLICATIONDATE","CASENUMBER","PLAN_STATUS","WORK_CLASS"]
        def fetch(url,p):
            if not url.endswith("/query"):
                return {"objectIdField":"OBJECTID","fields":[{"name":f} for f in fields]}
            if p.get("returnIdsOnly"):
                self.assertIn("2025-12-24",p["where"])
                return {"objectIds":[1,2]}
            return {"features":[{"attributes":{"OBJECTID":i,"CASENUMBER":"A","PLAN_STATUS":"Review","WORK_CLASS":"Subdivision"}} for i in [1,2]]}
        result=extract({"id":"wake-county-development","layer":"https://example.invalid"},fetch,datetime(2026,12,24,tzinfo=timezone.utc))
        self.assertEqual(result["rows"],2)
        self.assertEqual(result["unique_case_ids"],1)
        self.assertEqual(result["repeated_case_rows"],1)
        self.assertFalse(result["publication_allowed"])

    def test_rejects_incomplete_batch(self):
        fields=["OBJECTID","APPLICATIONDATE","CASENUMBER","PLAN_STATUS","WORK_CLASS"]
        def fetch(url,p):
            if not url.endswith("/query"):
                return {"objectIdField":"OBJECTID","fields":[{"name":f} for f in fields]}
            if p.get("returnIdsOnly"):
                return {"objectIds":[1]}
            return {"features":[]}
        with self.assertRaisesRegex(ValueError,"Incomplete batch"):
            extract({"id":"wake-county-development","layer":"https://example.invalid"},fetch)
