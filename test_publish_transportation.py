import unittest
from publish_transportation import public_snapshot
class PublicationTests(unittest.TestCase):
    def sample(self):
        return {"publication_allowed":False,"missing_tip_count":0,"distinct_tip_count":1,"feature_count":1,"checked_at":"2026-12-20","projects":[{"tip":"TEST","counties":["Wake"],"conflict_fields":[],"source_records":[{"TIP":"TEST","Route":"Test road","ConstructionYear":"2028","COMMENT":"Not published"}]}]}
    def test_minimal_public_fields(self):
        p=public_snapshot(self.sample(),{"Wake"})["projects"][0]
        self.assertEqual(p["years"],["2028"])
        self.assertNotIn("COMMENT",p)
    def test_unknown_county_rejected(self):
        with self.assertRaises(ValueError):public_snapshot(self.sample(),{"Harnett"})
    def test_incomplete_rejected(self):
        r=self.sample();r["feature_count"]=2
        with self.assertRaises(ValueError):public_snapshot(r,{"Wake"})
