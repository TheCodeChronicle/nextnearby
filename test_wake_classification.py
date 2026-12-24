import unittest
from wake_classification import classify, stage_rows

class ClassificationTests(unittest.TestCase):
    def row(self,status="Approved",kind="Food & Beverage Service"):
        return classify("cary-development-plans",{"id":"A","status":status,"kind":kind},"id","status","kind")
    def test_approved_is_not_open(self):
        r=self.row()
        self.assertTrue(r["review_candidate"])
        self.assertFalse(r["opening_verified"])
        self.assertFalse(r["publication_allowed"])
        self.assertEqual(r["category"],"restaurant_review")
    def test_unknown_and_terminal_statuses_excluded(self):
        for status in ["Complete","Withdrawn","Active","Unknown"]:
            self.assertFalse(self.row(status)["review_candidate"])
    def test_conflict_quarantined(self):
        s=stage_rows([self.row(),self.row("In Review")])
        self.assertEqual(s["conflicting_cases"],1)
        self.assertEqual(s["candidates"],[])
    def test_equivalent_duplicates(self):
        s=stage_rows([self.row(),self.row()])
        self.assertEqual(s["duplicate_rows"],1)
        self.assertEqual(len(s["candidates"]),1)
