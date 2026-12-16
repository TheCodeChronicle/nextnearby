import unittest
from pathlib import Path
from owner_command import snapshot, report

class OwnerCommandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = snapshot(Path(__file__).resolve().parent)
    def test_inventory_consistency(self):
        d = self.data
        self.assertEqual(d["municipal_records"], sum(d["municipal_by_town"].values()))
        self.assertEqual(d["municipal_records"], d["mapped_records"] + d["missing_coordinates"])
        self.assertGreater(d["research_records"], 0)
    def test_regional_counts(self):
        self.assertEqual(self.data["regions"], len(self.data["regional_status"]))
        for row in self.data["regional_status"]:
            self.assertLessEqual(row["places_with_municipal_records"], row["configured"])
    def test_report_is_local_and_readonly(self):
        html = report(self.data)
        self.assertIn("NextNearby", html)
        self.assertIn("No publication or administrative actions", html)
        self.assertNotIn("<script", html.lower())
    def test_escaping(self):
        data = dict(self.data, municipal_by_town={"<script>test</script>": 1})
        html = report(data)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
if __name__ == "__main__":
    unittest.main()
