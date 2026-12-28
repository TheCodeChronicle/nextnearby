import unittest
from datetime import date
from render import render_index

class PremiumHomeTests(unittest.TestCase):
    def setUp(self):
        self.page = render_index([], date(2026,12,15))

    def test_navigation_and_assets(self):
        for fragment in ('href="premium.css"', 'src="premium.js"', 'src="community-home.js"', 'href="community-home.css"', 'action="search/"', 'name="q"', 'href="map/"', 'href="regions/"', 'aria-label="Main navigation"', 'id="appearance"', 'id="nn-home-town-count"', 'href="submit-lead/"'):
            self.assertIn(fragment, self.page)

    def test_advertising_only_in_footer(self):
        header, rest = self.page.split("</header>", 1)
        main, footer = rest.split("<footer>", 1)
        self.assertNotIn('href="advertise/"', header)
        self.assertNotIn('href="advertise/"', main)
        self.assertIn('href="advertise/"', footer)

    def test_homepage_order(self):
        markers = ['class="hero"', 'id="my-towns"', 'id="nn-highlights"', 'id="nn-explore"', 'id="nn-centers"', 'id="nn-roads"', 'id="nn-civic"', 'id="areas"', '<footer>']
        positions = [self.page.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(self.page.count("data-nn-gps"), 2)
        self.assertIn('id="nn-overview" aria-pressed="true"', self.page)
        self.assertIn('id="nn-technical" aria-pressed="false"', self.page)
        self.assertIn('id="nn-footer-badge"', self.page)

    def test_compact_county_navigation(self):
        town = dict(name="Durham County",slug="durham-county",county="Durham",business=1,building=0,meetings=0,agenda_items=2,project_coverage="incomplete")
        page = render_index([town],date(2026,12,15))
        self.assertIn('href="counties/"', page)
        self.assertIn('href="regions/"', page)
        marker = '<details class="nn-home-directory"><summary>Browse towns and categories</summary>'
        self.assertEqual(page.count(marker), 1)
        visible, directory = page.split(marker, 1)
        self.assertNotIn('class="region-county"', visible)
        self.assertIn('class="region-county"', directory)
        self.assertIn('href="durham-county/"', directory)
        self.assertIn('href="search/?type=restaurants"', directory)
        self.assertIn('id="nn-town-filter"', page)

if __name__=="__main__":
    unittest.main()
