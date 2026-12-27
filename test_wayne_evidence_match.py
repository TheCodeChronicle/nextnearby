import unittest
from wayne_evidence_match import match, build, parcel_tokens, name_variants, relevance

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

    def test_labeled_parcel(self):
        p = dict(self.projects[0], parcels=["1234567890"])
        self.assertEqual(match("Parcel ID: 1234-567890", [p])[0]["reasons"], ["explicit_parcel_reference"])
        self.assertEqual(match("Invoice 1234567890", [p]), [])
        self.assertEqual(parcel_tokens("PIN: 1234-567890"), {"1234567890"})

    def test_alias_without_case(self):
        p = dict(self.projects[0], aliases=name_variants(self.projects[0]))
        self.assertEqual(match("Site plan for Generation Village", [p])[0]["reasons"], ["project_alias_phrase"])
        self.assertEqual(match("Generation Villages", [p]), [])

    def test_jurisdiction(self):
        self.assertEqual(match("Hearing CZ-04-26", self.projects, "Mount Olive"), [])
        result = match("Hearing CZ-04-26", self.projects, "Goldsboro")
        self.assertEqual(len(result), 1)
        self.assertFalse(result[0]["jurisdiction_confirmed"])

    def test_relevance_preserves_project_references(self):
        self.assertEqual(relevance("Site plan shall include setbacks", []), "policy_context")
        self.assertEqual(relevance("Application CZ-04-26 shall be heard", []), "project_reference")
        self.assertEqual(relevance("Commercial developments", []), "unresolved_context")
        self.assertEqual(relevance("Site plan shall be reviewed", [{"name":"example"}]), "project_reference")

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
