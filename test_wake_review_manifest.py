import unittest
from wake_review_manifest import build_manifest
from wake_recent_extraction import CONFIG

class ManifestTests(unittest.TestCase):
    def sources(self):
        return [{"id":s,"jurisdiction":"Test","layer":"https://example.invalid"} for s in CONFIG]
    def extract(self,s,include_candidates=False):
        assert include_candidates
        return {"cutoff":"2025-12-24","staging_summary":{"candidate_count":1},"candidates":[{"source_key":s["id"]+":a","source_id":s["id"],"publication_allowed":False,"opening_verified":False,"review_candidate":True}]}
    def test_manifest(self):
        m=build_manifest(self.sources(),self.extract)
        self.assertEqual(m["candidate_count"],3)
        self.assertTrue(all(r["evidence_url"]=="https://example.invalid" for r in m["candidates"]))
    def test_missing_source(self):
        with self.assertRaises(ValueError):
            build_manifest(self.sources()[:-1],self.extract)
    def test_unsafe_candidate(self):
        def unsafe(s,include_candidates=False):
            r=self.extract(s,include_candidates)
            r["candidates"][0]["publication_allowed"]=True
            return r
        with self.assertRaises(ValueError):
            build_manifest(self.sources(),unsafe)
