import unittest
from clayton_sync_adapter import prepare_clayton,SOURCE,LAYER
class ClaytonManifestTests(unittest.TestCase):
    def sources(self):
        return [{"id":SOURCE,"layer":LAYER,"publication_allowed":False}]
    def extraction(self,source,include_candidates=False):
        return {"publication_allowed":False,"candidate_count":1,"candidates":[{"source_key":SOURCE+":permit:a","source_id":SOURCE,"category":"commercial_review","stage":"planning_approved","development_name":"Test project","evidence_url":LAYER,"review_candidate":True,"opening_verified":False,"publication_allowed":False}]}
    def test_valid_manifest(self):
        row=prepare_clayton(self.sources(),self.extraction)[0]
        self.assertEqual(row["development_name"],"Test project")
        self.assertEqual(row["jurisdiction"],"Clayton")
        self.assertFalse(row["publication_allowed"])
    def test_unsafe_publication(self):
        def bad(s,include_candidates=False):
            r=self.extraction(s,include_candidates)
            r["candidates"][0]["publication_allowed"]=True
            return r
        with self.assertRaises(ValueError):
            prepare_clayton(self.sources(),bad)
    def test_duplicate_source(self):
        with self.assertRaises(ValueError):
            prepare_clayton(self.sources()*2,self.extraction)
