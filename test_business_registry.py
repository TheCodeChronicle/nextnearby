import unittest
from datetime import date
from publish_business_registry import collect,developments
class RegistryTests(unittest.TestCase):
    def test_independent_without_application(self):
        rows=collect(today=date(2026,12,16))
        self.assertEqual(len({b["id"] for b in rows}),len(rows))
        self.assertNotIn("application",next(b for b in rows if b["id"]=="great-clips-treelight"))
    def test_development_scope(self):
        rows=developments(today=date(2026,12,16))
        self.assertIsNone(next(r for r in rows if r["id"]=="sweetwater-town-center")["application"])
    def test_stale(self):
        self.assertTrue(all(r["review_due"] for r in collect(today=date(2027,4,1))))
