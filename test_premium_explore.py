import unittest
from publish_regions import page

class PremiumExploreTests(unittest.TestCase):
    def test_search_navigation(self):
        html=page("Search developments","<p>Body</p>","../")
        self.assertIn('href="../search/" aria-current="page"',html)
        self.assertIn('href="../premium-explore.css"',html)
        self.assertIn('src="../premium-town.js"',html)
    def test_map_navigation(self):
        self.assertIn('href="../map/" aria-current="page"',page("Explore development map","","../"))
    def test_nested_regions(self):
        html=page("Region <test>","","../../")
        self.assertIn('href="../../regions/" aria-current="page"',html)
        self.assertIn("Region &lt;test&gt;",html)
        self.assertIn('src="../../premium-explore.js"',html)
if __name__=="__main__":
    unittest.main()
