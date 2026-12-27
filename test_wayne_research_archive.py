import unittest
from wayne_research_archive import envelope, verify

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.report = {"publication_allowed":False,"records":[{"claim_verified":False,"manual_review":True,"excerpt":"Planning evidence"}]}
    def test_round_trip(self):
        a = envelope("wayne",self.report)
        self.assertEqual(verify(a),a)
        self.assertEqual(a,envelope("wayne",self.report))
    def test_tamper(self):
        a = envelope("wayne",self.report)
        a["payload"]["report"]["records"][0]["excerpt"]="Changed"
        with self.assertRaises(ValueError):
            verify(a)
    def test_publication_guard(self):
        for report in [{"publication_allowed":True,"records":[]},{"publication_allowed":False,"records":[{"claim_verified":True,"manual_review":True}]}]:
            with self.assertRaises(ValueError):
                envelope("wayne",report)
    def test_size_guard(self):
        self.report["records"][0]["excerpt"]="x"*2_000_001
        with self.assertRaises(ValueError):
            envelope("wayne",self.report)
