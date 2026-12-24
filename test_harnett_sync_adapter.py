import unittest
from harnett_sync_adapter import prepare_harnett,SOURCE,LAYER

class HarnettManifestTests(unittest.TestCase):
    def sources(self):
        return [{"id":SOURCE,"layer":LAYER,"publication_allowed":False}]
    def extraction(self,source,include_candidates=False):
        return {"publication_allowed":False,"staging_summary":{"candidate_count":1},"candidates":[{"source_key":SOURCE+":abc","source_id":SOURCE,"category":"subdivision","stage":"planning_review","review_candidate":True,"opening_verified":False,"publication_allowed":False}]}
    def test_manifest(self):
        row=prepare_harnett(self.sources(),self.extraction)[0]
        self.assertEqual(row["jurisdiction"],"Harnett County")
        self.assertIsNone(row["provisional_city"])
        self.assertEqual(row["evidence_url"],LAYER)
    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            prepare_harnett([],self.extraction)
    def test_unsafe_publication(self):
        def bad(s,include_candidates=False):
            r=self.extraction(s,include_candidates)
            r["candidates"][0]["publication_allowed"]=True
            return r
        with self.assertRaises(ValueError):
            prepare_harnett(self.sources(),bad)
