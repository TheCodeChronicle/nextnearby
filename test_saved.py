import unittest
from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
from render import render_index
from publish_saved import generate
class SavedTests(unittest.TestCase):
    def test_home_links(self):
        html=render_index([],date(2026,12,16))
        self.assertIn('href="search/?type=restaurants"',html)
        self.assertIn('href="saved/"',html)
    def test_saved_page(self):
        with TemporaryDirectory() as tmp:
            generate(Path(tmp))
            html=(Path(tmp)/"docs/saved/index.html").read_text()
            self.assertIn('href="../saved/" aria-current="page"',html)
            self.assertIn('src="../favorites.js"',html)
            self.assertIn('id="saved-results"',html)
if __name__=="__main__":
    unittest.main()
