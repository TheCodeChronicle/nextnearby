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
    def test_civicclerk_pagination_and_identity(self):
        import civicclerk
        from urllib.parse import parse_qs
        since, until = date(2026, 12, 1), date(2027, 1, 1)
        def pages(url):
            offset = int(parse_qs(urlsplit(url).query)["$skip"][0])
            return {"value": [{"id": offset+1}] if offset < 2 else []}
        self.assertEqual([r["id"] for r in civicclerk.fetch_events("pinehurstnc", since, until, pages)], [1,2])
        with self.assertRaisesRegex(RuntimeError, "Repeated"):
            civicclerk.fetch_events("pinehurstnc", since, until, lambda _: {"value":[{"id":1}]})
        with self.assertRaisesRegex(RuntimeError, "identity"):
            civicclerk.fetch_events("pinehurstnc", since, until, lambda _: {"value":[{"id":"bad"}]})
        with self.assertRaisesRegex(RuntimeError, "response"):
            civicclerk.fetch_events("pinehurstnc", since, until, lambda _: {"value":{}})
        event = dict(id=1,categoryName="Planning Board",startDateTime="2026-12-10T18:00:00Z",
                     publishedFiles=[dict(type="Agenda",fileId=2)])
        self.assertEqual(len(civicclerk.listings([event],"pinehurstnc",["Planning Board"])),1)
        self.assertFalse(civicclerk.listings([dict(event,startDateTime="2026-02-30")],"pinehurstnc",["Planning Board"]))
        self.assertFalse(civicclerk.listings([dict(event,publishedFiles=[dict(type="Agenda",fileId="bad")])],"pinehurstnc",["Planning Board"]))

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

    def test_pinebluff_scans_require_dated_header_and_cache_by_document(self):
        href = "//img1.wsimg.com/blobby/go/6b36e31f-9195-45ee-b869-44ca81650be6/downloads/6eced6aa-19d7-4fb1-950f-3f5df5662562/December%202026%20agenda.pdf"
        page = f'<a href="{href}?ver=1">agenda</a><a href="https://example.org/file.pdf">skip</a>'
        header = "Town of Pinebluff Regular Meeting of the Board 6:30 P.M. December 9, 2026 AGENDA"
        rows, errors = pdflist.pinebluff_agendas(page, {}, lambda url:b"test", lambda data:header)
        self.assertEqual(errors,0)
        self.assertEqual([r["meeting_date"] for r in rows],["2026-12-09"])
        known = {r["id"]:r for r in rows}
        cached, failures = pdflist.pinebluff_agendas(page.replace("ver=1","ver=2"), known, self.fail)
        self.assertEqual((len(cached), failures),(1,0))
        self.assertTrue(cached[0]["url"].endswith("?ver=2"))
        self.assertEqual(pdflist.pinebluff_agendas(page,{},lambda url:b"",lambda data:"Minutes November 19, 2026"),([],1))

    def test_pinebluff_ocr_preserves_metadata_on_failure(self):
        from unittest.mock import patch
        from copy import deepcopy
        day = date(2026, 12, 18)
        old = dict(id="pinebluff-test", url="https://example.org/agenda.pdf",
                   meeting_date="2026-12-09", board="Board of Commissioners",
                   title="Regular board meeting", metadata_only=True,
                   first_seen="2026-12-18", baseline=True, items=[], ti=True)
        state = {"agendas": {old["id"]: deepcopy(old)}}
        listing = dict(old, format="pinebluff_ocr")
        listing.pop("metadata_only")
        wrong = "Town of Pinebluff Regular Meeting of the Board 6:30 P.M. December 10, 2026 AGENDA"
        with patch("pdflist.pinebluff_full_text", return_value=wrong):
            self.assertEqual(scrape.update(state,[listing],day,lambda _:b"pdf"),[])
        self.assertEqual(state["agendas"][old["id"]],old)
        with patch("pdflist.pinebluff_full_text", side_effect=ValueError("Unreadable scan")):
            self.assertEqual(scrape.update(state,[listing],day,lambda _:b"pdf"),[])
        self.assertEqual(state["agendas"][old["id"]],old)
        correct = "Town of Pinebluff Regular Meeting of the Board 6:30 P.M. December 9, 2026 AGENDA"
        with patch("pdflist.pinebluff_full_text", return_value=correct):
            self.assertEqual(len(scrape.update(state,[listing],day,lambda _:b"pdf")),1)
        row = state["agendas"][old["id"]]
        self.assertFalse(row.get("metadata_only"))
        self.assertEqual(row["first_seen"],old["first_seen"])
        self.assertEqual(row["baseline"],old["baseline"])

    def test_pinebluff_identity_fallback(self):
        from unittest.mock import patch
        day = date(2026, 12, 18)
        listing = dict(id="pinebluff-test", url="https://example.org/agenda.pdf",
                       meeting_date="2026-12-09", board="Board of Commissioners",
                       title="Regular board meeting", format="pinebluff_ocr")
        header = "Town of Pinebluff Regular Meeting of the Board 6:30 P.M. December 9, 2026 AGENDA"
        wrong = header.replace("December 9", "December 10")
        state = {"agendas": {}}
        with patch("pdflist.pinebluff_full_text", return_value=wrong), patch("pdflist.pinebluff_header", return_value=header) as fallback:
            self.assertEqual(scrape.update(state,[listing],day,lambda _:b"pdf"),[])
            fallback.assert_not_called()
        with patch("pdflist.pinebluff_full_text", return_value="OCR text without a recognized meeting header"), patch("pdflist.pinebluff_header", return_value=header):
            self.assertEqual(len(scrape.update(state,[listing],day,lambda _:b"pdf")),1)
        self.assertIsNone(pdflist.pinebluff_meeting_date("Minutes December 9, 2026"))
        self.assertEqual(pdflist.pinebluff_meeting_date(header),"2026-12-09")

    def test_pinebluff_ocr_rejects_non_pdf(self):
        with self.assertRaises(ValueError):
            pdflist.pinebluff_full_text(b"<html>not a document</html>")

    def test_moore_and_montgomery_coverage(self):
        from municipal_directory import regional_groups, roster
        towns = [json.loads(path.read_text()) for path in (ROOT/"towns").glob("*.json")]
        groups = regional_groups(towns)
        for county in ("Moore","Montgomery"):
            actual = [x["name"] for x in groups[county]]
            expected = [name for name,_,_,parts in roster()["municipalities"].values() if county in parts]
            self.assertCountEqual(actual,expected)
            self.assertEqual([x["slug"] for x in groups[county] if x["name"]=="Candor"],["candor"])
        for town in groups["Moore"]:
            records = json.loads((ROOT/"data"/town["slug"]/"projects.json").read_text())
            self.assertTrue(records)
            for row in records.values():
                if row.get("manual_review"):
                    self.assertTrue(urlsplit(row["link"]).hostname)
                    date.fromisoformat(row["verified_on"])
