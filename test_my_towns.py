import unittest
from datetime import date
from tempfile import TemporaryDirectory
from pathlib import Path
from render import render_index
from publish_saved import generate
class MyTownsTests(unittest.TestCase):
    def test_home(self):
        html=render_index([],date(2026,12,16))
        self.assertIn('id="followed-home"',html)
        self.assertIn('src="my-towns.js"',html)
    def test_saved(self):
        with TemporaryDirectory() as tmp:
            generate(Path(tmp))
            html=(Path(tmp)/"docs/saved/index.html").read_text()
            self.assertIn('id="followed-list"',html)
            self.assertIn('href="../search/?following=1"',html)
            self.assertIn('id="nn-followed-query"',html)
            self.assertIn('id="nn-followed-summary"',html)
            self.assertIn('id="follow-feedback"',html)
if __name__=="__main__":
    unittest.main()
