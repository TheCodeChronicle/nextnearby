import unittest
from business_categories import tags
class CategoryTests(unittest.TestCase):
    def test_named_brands(self):
        self.assertEqual(tags({"name":"7 Brew Coffee"},"business"),["coffee"])
        self.assertEqual(tags({"name":"Publix site plan"},"business"),["grocery"])
    def test_unambiguous_title(self):
        self.assertEqual(tags({"name":"Medical Office Development"},"business"),["health"])
    def test_description_not_tenant(self):
        self.assertEqual(tags({"name":"Site plan","description":"Next to Starbucks"},"business"),["unclassified"])
    def test_noncommercial(self):
        self.assertEqual(tags({"name":"Restaurant neighborhood"},"homes"),[])
    def test_ambiguous_brand(self):
        self.assertEqual(tags({"name":"Burlington Road"},"business"),["unclassified"])
    def test_mixed_use(self):
        self.assertEqual(tags({"name":"Hotel and retail development"},"business"),["retail","hotels"])
if __name__=="__main__":
    unittest.main()
