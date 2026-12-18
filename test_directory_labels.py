import unittest
from datetime import date
from render import render_index

class DirectoryTests(unittest.TestCase):
    def test_county_separate_from_city(self):
        base=dict(county="Durham",business=1,building=0,meetings=0,agenda_items=2,commercial_leads=0,project_coverage="incomplete")
        page=render_index([dict(base,name="Durham",slug="durham"),dict(base,name="Durham County",slug="durham-county")],date(2026,12,15))
        self.assertIn("5 municipalities + county records",page)
        self.assertIn("Durham County planning records",page)
        self.assertIn("1 business project tracked",page)
        self.assertNotIn("0 being built now",page)
        self.assertNotIn("0 potential commercial agenda leads",page)
        self.assertIn('href="durham-county/"',page)
if __name__=="__main__":
    unittest.main()
