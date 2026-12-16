import unittest
from datetime import date
from verified_tenants import tenants
class TenantTests(unittest.TestCase):
    def test_split(self):
        rows=tenants("Holly Springs",{"number":"18-DP-15"},date(2026,12,16))
        self.assertEqual([r["status"] for r in rows],["open","coming_soon"])
    def test_scope(self):
        self.assertEqual(tenants("Other",{"number":"18-DP-15"},date(2026,12,16)),[])
        self.assertEqual(tenants("Holly Springs",{"number":"other"},date(2026,12,16)),[])
    def test_review(self):
        self.assertTrue(all(r["review_due"] for r in tenants("Holly Springs",{"number":"18-DP-15"},date(2027,4,1))))
    def test_future(self):
        self.assertEqual(tenants("Holly Springs",{"number":"18-DP-15"},date(2026,12,15)),[])
