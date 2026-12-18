import json
import unittest
from datetime import date
from pathlib import Path
from pdflist import minutes_archive

ROOT = Path(__file__).parent
TOWNS = "eastover falcon fayetteville godwin hope-mills linden spring-lake stedman wade".split()


class CumberlandTests(unittest.TestCase):
    def test_catalog_and_evidence(self):
        catalog = json.loads((ROOT/"regions.json").read_text())
        region = next(r for r in catalog["regions"] if r["id"] == "nc-fayetteville")
        self.assertEqual(region["status"], "active")
        self.assertEqual(set(catalog["places"]["nc-falcon"]["counties"]), {"Cumberland","Sampson"})
        for town in TOWNS:
            self.assertIn("nc-"+town, region["place_ids"])
            config = json.loads((ROOT/"towns"/(town+".json")).read_text())
            self.assertEqual(config["county"], "Cumberland")
            rows = json.loads((ROOT/"data"/town/"projects.json").read_text())
            self.assertTrue(rows)
            for row in rows.values():
                if town != "fayetteville" and row.get("manual_review"):
                    self.assertTrue(row["link"].startswith("https://"))
                    date.fromisoformat(row["verified_on"])

    def test_map_directory(self):
        from publish_map import collect
        data = collect(ROOT)
        self.assertEqual(sum(p["unmapped"] for p in data["places"].values()),data["missing_or_invalid_coordinates"])
        for town in TOWNS:
            self.assertEqual(data["places"][town.replace("-"," ").title()]["slug"],town)

    def test_minutes_are_not_agendas(self):
        day = date(2026,12,17)
        good = '<a href="/2026-9-8-Minutes-Town-Council.pdf">September</a>'
        page = good*2+'<a href="/2027-1-1-Minutes.pdf">Future</a><a href="/2026-2-31-Minutes.pdf">Invalid</a><a href="https://other.example/2026-9-8-Minutes.pdf">Other</a>'
        rows = minutes_archive(page,"https://www.eastovernc.com","eastover",day)
        self.assertEqual([r["date"] for r in rows],["2026-09-08"])
        for town,doc in (("wade","webdocs/Meeting Minutes/2025-05-13.pdf"),("falcon","Board-Meeting-June-16-2025.pdf")):
            rows = minutes_archive(f'<a href="{doc}">PDF</a>',"https://example.org",town,day)
            self.assertEqual(len(rows),1)
            self.assertNotIn(" ",rows[0]["url"])
