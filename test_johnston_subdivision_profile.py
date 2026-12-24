import unittest
from johnston_subdivision_profile import profile
class ProfileTests(unittest.TestCase):
    def test_groups_not_projects(self):
        def reader(p):
            if p.get("returnCountOnly"):
                return {"count":12 if p["where"]=="1=1" else 10}
            return {"features":[{"attributes":{"lot_count":6}},{"attributes":{"lot_count":4}}]}
        result=profile(reader)
        self.assertEqual(result["lot_records"],12)
        self.assertEqual(result["sampled_subdivision_groups"],2)
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["planning_status_verified"])
    def test_invalid_counts(self):
        with self.assertRaises(ValueError):
            profile(lambda p:{"count":-1})
    def test_truncated_groups(self):
        def reader(p):
            return {"count":12} if p.get("returnCountOnly") else {"features":[{"attributes":{"lot_count":4}}]}
        self.assertFalse(profile(reader)["group_sample_complete"])
