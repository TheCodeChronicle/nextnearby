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
