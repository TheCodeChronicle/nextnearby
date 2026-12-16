import unittest
from command_lab import render
from monetization import load
class CommandLabTests(unittest.TestCase):
    def test_offline_and_disabled(self):
        page=render(load())
        self.assertIn("Offline test mode",page)
        self.assertIn("default-src 'none'",page)
        self.assertNotIn("<script src=",page)
        self.assertNotIn("fetch(",page)
    def test_pricing(self):
        page=render(load())
        for cents in (399,1999,7999,4900,79900):
            self.assertIn(f'data-rate="{cents}"',page)
    def test_escaping(self):
        c=load();c["plans"][0]["name"]="<script>unsafe</script>"
        self.assertNotIn("<script>unsafe</script>",render(c))
if __name__=="__main__":unittest.main()
