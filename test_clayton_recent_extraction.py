import unittest
from clayton_recent_extraction import classify,extract,FIELDS,SOURCE,LAYER
from wake_classification import stage_rows
class ClaytonExtractionTests(unittest.TestCase):
    def row(self,**kw):
        return {"OBJECTID":1,"Permit_ID":"P-1","Development_Name":"Test project","Status":"Approved","Development_Type":"Commercial",**kw}
    def test_approval_not_open(self):
        r=classify(self.row())
        self.assertEqual(r["category"],"commercial_review")
        self.assertTrue(r["review_candidate"])
        self.assertFalse(r["opening_verified"])
        self.assertFalse(r["publication_allowed"])
    def test_missing_permit_uses_global_id(self):
        r=classify(self.row(Permit_ID=None,GlobalID="abc"))
        self.assertEqual(r["source_key"],SOURCE+":global:abc")
    def test_unknown_excluded(self):
        self.assertFalse(classify(self.row(Status="Complete"))["review_candidate"])
    def test_conflict(self):
        self.assertEqual(stage_rows([classify(self.row()),classify(self.row(Status="Proposed"))])["conflicting_cases"],1)
    def test_incomplete_batch(self):
        def fetch(url,p):
            if not url.endswith("/query"):
                return {"fields":[{"name":f} for f in FIELDS]}
            if p.get("returnCountOnly"):
                return {"count":1}
            if p.get("returnIdsOnly"):
                return {"objectIds":[1]}
            return {"features":[]}
        with self.assertRaisesRegex(ValueError,"Incomplete batch"):
            extract({"id":SOURCE,"layer":LAYER,"publication_allowed":False},fetch)
