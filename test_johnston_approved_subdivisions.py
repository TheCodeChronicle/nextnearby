import unittest
from johnston_approved_subdivisions import extract
class ApprovedTests(unittest.TestCase):
    def page(self,body):
        return "<h1>Approved Subdivisions 2026</h1><h2>January</h2>"+body
    def test_project(self):
        row=extract(self.page("<h4>Test Project</h4><ul><li>Owner: Private Person</li><li>Site Data: 12.3 acres, 23 lots</li><li>Locational Data: In Micro Township.</li></ul>"))[0]
        self.assertEqual(row["lots"],23)
        self.assertEqual(row["township"],"Micro")
        self.assertIsNone(row["provisional_city"])
        self.assertFalse(row["publication_allowed"])
        self.assertNotIn("Private Person",str(row))
    def test_missing_lots(self):
        with self.assertRaises(ValueError): extract(self.page("<h4>Test</h4>"))
    def test_duplicate(self):
        with self.assertRaises(ValueError): extract(self.page("<h4>Test</h4><li>Site Data: 2 lots</li>"*2))
    def test_none_month(self):
        rows=extract(self.page("<h4>None</h4><h2>April</h2><h4>Test</h4><li>Site Data: 3 lots</li>"))
        self.assertEqual(len(rows),1)
