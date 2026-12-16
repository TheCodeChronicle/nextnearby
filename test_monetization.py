import unittest
from monetization import load,validate,preview,scenario

class MonetizationTests(unittest.TestCase):
    def test_billing_off(self):
        c=load();c["billing_enabled"]=True
        with self.assertRaises(ValueError):validate(c)
    def test_no_enforcement(self):
        c=load();c["enforcement_enabled"]=True
        with self.assertRaises(ValueError):validate(c)
    def test_inherited_features(self):
        self.assertIn("browse",preview(load(),"business")["features"])
        self.assertIn("alerts",preview(load(),"pro")["features"])
    def test_revenue(self):
        self.assertEqual(scenario(load(),{"plus":10},{"town":2})["gross_monthly_cents"],13790)
    def test_negative_counts(self):
        with self.assertRaises(ValueError):scenario(load(),{"plus":-1},{})
    def test_sponsor_integrity(self):
        c=load();c["policy"]["sponsors_cannot_change_editorial_records"]=False
        with self.assertRaises(ValueError):validate(c)
if __name__=="__main__":unittest.main()
