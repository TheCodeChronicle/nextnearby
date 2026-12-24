import unittest
from harnett_classification import classify, stage

class HarnettTests(unittest.TestCase):
    def row(self,kind="SUBDIVISION",subtype="MAJOR PRELIMINARY",status="APPROVED"):
        return {"PROJECT_NO":"CASE-1","PROJECTTYPE":kind,"PROJECTSUBTYPE":subtype,"STATUS":status}
    def test_subdivision(self):
        r=classify(self.row())
        self.assertTrue(r["review_candidate"])
        self.assertEqual(r["category"],"subdivision")
        self.assertFalse(r["publication_allowed"])
        self.assertFalse(r["opening_verified"])
    def test_commercial(self):
        r=classify(self.row("PRE DEVELOPMENT","COMMERCIAL SITE PLAN","UNDER REVIEW"))
        self.assertEqual(r["category"],"commercial_review")
        self.assertEqual(r["stage"],"planning_review")
    def test_exclusions(self):
        for r in [self.row(status="COMPLETED"),self.row(status="HOLD"),self.row("MHP CERTIFICATE",""),self.row(subtype="EXEMPT EXISTING PARCELS")]:
            self.assertFalse(classify(r)["review_candidate"])
    def test_duplicate_and_conflict(self):
        self.assertEqual(stage([self.row(),self.row()])["duplicate_rows"],1)
        r=stage([self.row(),self.row(status="UNDER REVIEW")])
        self.assertEqual(r["conflicting_cases"],1)
        self.assertEqual(r["candidates"],[])
