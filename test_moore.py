import json
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import pdflist
import scrape
from publish_business_registry import collect

ROOT = Path(__file__).resolve().parent
BASE = "https://www.townofcarthage.org"


class MooreCountyTests(unittest.TestCase):
    def test_carthage_date_formats_and_invalid_links(self):
        paths = ["/boc-files/boc-agenda-packet_january-20-2026.pdf",
                 "/planning-board/agendas/agenda-packet-11-6-2026.pdf",
                 "/boc-files/agenda_2-30-26.pdf", "/boc-files/agenda-cancelled_2-17-26.pdf",
                 "/boc-files/agenda-minutes_2-14-26.pdf", "https://example.org/boc-files/agenda_3-14-26.pdf"]
        rows = pdflist.carthage_packets("".join(f'<a href="{path}">Link</a>' for path in paths), BASE)
        self.assertEqual([(r["meeting_date"],r["board"]) for r in rows],
                         [("2026-11-06","Planning Board"),("2026-01-20","Board of Commissioners")])

    def test_amended_packet_preserves_original(self):
        original = '<a href="/boc-files/agenda_1-20-26.pdf">Original</a>'
        amended = original.replace("/agenda", "/amended-agenda")
        state = {"agendas": {}}
        for markup in (original, amended+original, original+amended):
            rows = pdflist.carthage_packets(markup, BASE)
            self.assertEqual(len(rows),1)
            scrape.update(state,rows,date(2026,12,18))
        self.assertEqual(len(state["agendas"]),1)
        row = next(iter(state["agendas"].values()))
        self.assertIn("amended",row["url"])
        self.assertEqual(row["previous_urls"], [BASE+"/boc-files/agenda_1-20-26.pdf"])
        self.assertEqual(row["items"], [])

    def test_sources_and_statuses(self):
        records = {}
        for slug in ("aberdeen","carthage","southern-pines","pinehurst"):
            town = json.loads((ROOT/"towns"/(slug+".json")).read_text())
            self.assertEqual(town["county"],"Moore")
            data = json.loads((ROOT/"data"/slug/"projects.json").read_text())
            self.assertTrue(data)
            for key,p in data.items():
                if not p.get("manual_review"):
                    continue
                self.assertEqual(urlsplit(p["link"]).scheme,"https")
                date.fromisoformat(p["verified_on"])
                records[town["name"],key] = p
        linked = [b for b in collect(today=date(2026,12,18)) if b["town"] in ("Aberdeen","Southern Pines") and b.get("project_key")]
        self.assertTrue({"7-brew-aberdeen","whataburger-southern-pines","starbucks-morganton-park","nova-vita-aberdeen"} <= {b["id"] for b in linked})
        for b in linked:
            self.assertEqual(b["status"],records[b["town"],b["project_key"]]["status"].lower())
