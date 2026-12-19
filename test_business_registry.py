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
    def test_town_preview(self):
        from publish_business_registry import business_preview
        preview = business_preview(date(2026,12,17), "Wendell")
        self.assertIn("Great Clips", preview)
        self.assertIn("Tropical Smoothie Cafe", preview)
        self.assertNotIn("Paris Baguette", preview)
        self.assertIn("?town=Wendell", preview)

    def test_future_listings_excluded(self):
        from publish_business_registry import business_preview
        self.assertEqual("",business_preview(date(2000,1,1)))

    def test_proposals_are_not_openings(self):
        rows = {b["id"]:b for b in collect(today=date(2026,12,17))}
        self.assertEqual(rows["chase-gold-leaf"]["status"],"under_review")
        self.assertEqual(rows["dutch-bros-coffee-sanford"]["status"],"proposed")
        self.assertEqual(rows["kiichi-ramen-academy"]["status"],"announced")
        self.assertNotIn("chase-gold-leaf", {r["id"] for r in collect(today=date(2026,12,16))})

    def test_wake_scope(self):
        from publish_business_registry import wake_scope
        primary = wake_scope() - {"Wake County"}
        self.assertEqual(len(primary), 12)
        self.assertTrue({"Raleigh", "Morrisville", "Wake Forest"} <= primary)
        self.assertFalse({"Clayton", "Angier", "Durham"} & primary)

    def test_southern_wake_evidence(self):
        listings = {b["id"]: b for b in collect(today=date(2026,12,19))}
        for ident, stage in [("panda-express-fuquay-varina","approved"),
                             ("sprouts-farmers-market-fuquay-varina","under_review")]:
            self.assertEqual(listings[ident]["status"], stage)
            self.assertIn("/projects/", listings[ident]["supporting_source"])
        self.assertEqual(listings["cold-stone-creamery-holly-springs"]["status"], "open")
        self.assertNotEqual(listings["little-caesars-fuquay-varina"]["status"], "open")
