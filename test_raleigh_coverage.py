import unittest
from datetime import date
import raleigh_coverage
import raleigh_source_check as sc


class Coverage(unittest.TestCase):
    def test_build(self):
        r = raleigh_coverage.build({"a": {"name": "Shop", "description": "Near Capital Blvd.", "group": "business",
                                          "status": "proposed", "hearing_date": "2027-01-05"}}, date(2026, 12, 27))
        self.assertEqual(r["by_corridor"], {"Capital Boulevard": ["a"]})
        self.assertEqual(r["by_status"], {"Proposed": ["a"]})
        self.assertEqual(len(r["upcoming_hearings"]), 1)

    def test_200_without_content_is_not_healthy(self):
        self.assertEqual(sc.check("u", "Case", lambda u: (u, "Page moved"))["status"], "content_missing")


if __name__ == "__main__":
    unittest.main()
