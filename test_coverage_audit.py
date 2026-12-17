import unittest
from coverage_audit import audit, preserve
from pdflist import listings
from business_evidence import opening_label


class CoverageTests(unittest.TestCase):
    def test_dated_pdf(self):
        page = """<a href='Agenda010826.pdf?t=2026'><a href="2024-07-22%20BPB%20Agenda.pdf">
        <a href="Agenda023126.pdf"><a href="Minutes010826.pdf">"""
        rows = listings(page, "https://example.org")
        self.assertEqual([x["meeting_date"] for x in rows], ["2026-01-08","2024-07-22"])

    def test_manual(self):
        old = {"a": {"manual_review":True,"status":"Delayed"}}
        new = {"a": {"status":"Approved"}}
        self.assertEqual(preserve(old,new)[0]["incoming"]["status"], "Approved")
        self.assertEqual(new, old)
        self.assertIn("not independently",opening_label({"status":"Open"}))

    def test_shared_places(self):
        rows = audit()
        self.assertEqual(sum(r[0]=="Hillsborough" for r in rows),1)
        self.assertTrue(any(r[0]=="Mebane" for r in rows))

    def test_archives(self):
        self.assertEqual(listings('<a href="Agenda/11-23-26.pdf">Agenda</a>', "https://www.broadwaync.com")[0]["meeting_date"],"2026-11-23")
        from pdflist import harnett_packets
        page = '<a href="DocView.aspx?dbid=0&amp;id=6687735&amp;repo=HarnettCounty">December 15, 2026 Regular Meeting</a>'
        self.assertEqual(harnett_packets(page, "Board")[0]["meeting_date"],"2026-12-15")
        self.assertFalse(harnett_packets(page.replace("DocView", "https://example.com/DocView"), "Board"))

    def test_history(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from datetime import date
        from coverage_audit import archive_missing, read
        with TemporaryDirectory() as tmp:
            archive_missing(Path(tmp), {"a":{"status":"Proposed"}}, {}, date.today())
            self.assertEqual(read(Path(tmp)/"project-archive.json")["a"][0]["project"]["status"],"Proposed")

    def test_spaces(self):
        row = listings('<a href="Agendas and Minutes/Agenda010826.pdf">','https://www.coatsnc.org')[0]
        self.assertIn('Agendas%20and%20Minutes',row['url'])
