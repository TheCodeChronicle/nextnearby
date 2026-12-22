import unittest
from datetime import date
from render import render_index

class PremiumHomeTests(unittest.TestCase):
    def test_navigation_and_assets(self):
        page=render_index([],date(2026,12,15))
        for fragment in ('href="premium.css"', 'src="premium.js"', 'action="search/"', 'name="q"', 'href="search/?category=business"', 'href="map/"', 'href="regions/"', 'aria-label="Main navigation"', 'id="appearance"'):
            self.assertIn(fragment,page)
    def test_partner_invitation(self):
        page=render_index([],date(2026,12,15))
        self.assertEqual(page.count('id="nn-partner-title"'),1)
        self.assertIn('class="nn-header-advertise" href="advertise/"',page)
        self.assertIn('class="nn-partner-cta" href="advertise/"',page)
        self.assertIn("Local growth. Local visibility.",page)
    def test_preserves_county_records(self):
        t=dict(name="Durham County",slug="durham-county",county="Durham",business=1,building=0,meetings=0,agenda_items=2,project_coverage="incomplete")
        page=render_index([t],date(2026,12,15))
        self.assertIn('href="durham-county/"',page)
        self.assertIn("Durham County planning records",page)
        self.assertNotIn("0 towns",page)
if __name__=="__main__":
    unittest.main()
