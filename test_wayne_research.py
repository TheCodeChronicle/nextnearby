"""Regression checks for Wayne County research staging, not factual verification."""
import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent

class WayneResearchTests(unittest.TestCase):
    def test_review_boundary_and_bilingual_records(self):
        data = json.loads((ROOT / "research/development-candidates-wayne.json").read_text())
        self.assertIs(data["publication_allowed"], False)
        seen = set()
        for row in data["records"]:
            key = (row["jurisdiction"], row["name"])
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertIs(row["opening_verified"], False)
            self.assertIs(row["manual_review"], True)
            for field in ("description", "description_es", "reported_stage", "source_type"):
                self.assertTrue(row[field].strip(), (key, field))
            url = urlsplit(row["source"])
            self.assertEqual(url.scheme, "https")
            self.assertTrue(url.hostname)
            self.assertIsNone(url.username)
        self.assertGreaterEqual(len(seen), 12)

    def test_county_roster(self):
        roster = json.loads((ROOT / "nc-municipalities.json").read_text())
        catalog = json.loads((ROOT / "regions.json").read_text())
        expected = {key for key, row in roster["municipalities"].items() if "Wayne" in row[3]}
        region = next(r for r in catalog["regions"] if r["id"] == "nc-wayne")
        self.assertEqual(set(region["place_ids"]), expected)
        self.assertEqual(len(expected), 7)
        self.assertIn("Duplin", catalog["places"]["nc-mount-olive"]["counties"])

if __name__ == "__main__":
    unittest.main()
