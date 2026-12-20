import unittest
from business_categories import tags
class CategoryTests(unittest.TestCase):
    def test_individual_directory_categories(self):
        from business_categories import listing_tags
        self.assertEqual(listing_tags({"name":"Target"}),["retail"])
        self.assertEqual(listing_tags({"name":"Target Road"}),["unclassified"])
        self.assertEqual(listing_tags({"name":"Little Caesars","site":"Shopping Center"}),["restaurants"])
        self.assertEqual(listing_tags({"name":"Flying Biscuit Cafe"}),["restaurants","coffee"])
        self.assertEqual(listing_tags({"name":"Lowes Foods"}),["grocery"])
        self.assertEqual(listing_tags({"name":"BJ’s Wholesale Club"}),["retail"])
    def test_explicit_project_uses(self):
        for name, category in [
            ("Alpaca Chicken - Clayton", "restaurants"), ("Burger King Drive Thru", "restaurants"),
            ("7Brew of Wake Forest", "coffee"), ("Scooter’s Coffee", "coffee"),
            ("Urgent Care", "health"), ("Fenton - PNC Bank - Lot 4A", "services"),
            ("Bridge Street Industrial Flex", "industrial"),
            ("Tower and Storage Tanks", "unclassified"), ("Weaver Dairy Road", "unclassified"),
            ("Office Park Road", "unclassified"), ("Bank Street", "unclassified")]:
            with self.subTest(name=name):
                self.assertIn(category, tags({"name":name}, "business"))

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
