import unittest
from wayne_evidence_match import match, build

class EvidenceMatchTests(unittest.TestCase):
    def setUp(self):
        self.projects = [{"name":"Generation Village CZ-04-26","jurisdiction":"Goldsboro","key":"1","origin":"research","cases":["cz0426"],"parcels":[]}]

    def test_case(self):
        self.assertEqual(match("Hearing for CZ-04-26", self.projects)[0]["reasons"], ["explicit_case_reference"])
        self.assertEqual(match("Hearing for CZ-04-27", self.projects), [])

    def test_name(self):
        p = dict(self.projects[0], name="Generation Village", cases=[])
        self.assertEqual(match("Site plan for Generation Village", [p])[0]["reasons"], ["exact_name_phrase"])
        self.assertEqual(match("Generation Villages", [p]), [])

    def test_guard_and_stale(self):
        group = {"sha256":"abc","urls":["https://www.waynegov.com/test.pdf"],"evidence":[{"page":1,"excerpt":"CZ-04-26","categories":["rezoning"]}]}
        result = build({"publication_allowed":False,"retained_review_groups":[group]}, self.projects)
        self.assertEqual(result["matched_count"],1)
        self.assertEqual(result["records"][0]["freshness"],"stale")
        self.assertFalse(result["records"][0]["claim_verified"])
        with self.assertRaises(ValueError):
            build({"publication_allowed":True},self.projects)

if __name__ == "__main__":
    unittest.main()
