import unittest
from datetime import date, timedelta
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
        sample = collect(today=date(2027,4,1))
        self.assertTrue(sample)
        latest = max(date.fromisoformat(row["verified"]) for row in sample)
        for days in (90, 91):
            today = latest + timedelta(days=days)
            rows = collect(today=today)
            self.assertTrue(any(date.fromisoformat(r["verified"]) == latest for r in rows))
            for row in rows:
                checked = date.fromisoformat(row["verified"])
                self.assertEqual(row["review_due"], (today - checked).days > 90, row["id"])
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

    def test_card_categories_follow_the_published_registry(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import publish_business_registry as registry
        from business_categories import CATEGORIES, listing_tags
        records = collect(today=date(2026, 12, 19))
        with TemporaryDirectory() as temp, patch.object(registry, "collect", return_value=records), \
             patch.object(registry, "developments", return_value=[]), \
             patch.object(registry, "wake_scope", return_value=set()):
            registry.generate(Path(temp))
            output = Path(temp) / "docs" / "business-verification"
            types = json.loads((output / "categories.json").read_text())
            rows = json.loads((output / "registry.json").read_text())["businesses"]
            self.assertEqual(types, {r["id"]: listing_tags(r) for r in rows})
            self.assertTrue(all(tags and set(tags) <= CATEGORIES.keys() for tags in types.values()))
            self.assertEqual({r["id"]: r["status"] for r in records},
                             {r["id"]: r["status"] for r in rows})
