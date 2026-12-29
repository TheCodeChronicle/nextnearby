import unittest
from aberdeen_archive import extract

class ArchiveTests(unittest.TestCase):
    def test_labeled_documents(self):
        page='<table><tr><td>12/14/2026</td><td><a href="/docview.aspx?id=1">Agenda</a><a href="/docview.aspx?id=2">Minutes</a><a href="/docview.aspx?id=3">Packet</a></td></tr></table>'
        result=extract(page,"Town Board")
        self.assertFalse(result["publication_allowed"])
        self.assertEqual({r["kind"] for r in result["records"]},{"agenda","minutes","packet"})
        self.assertTrue(all(r["meeting_date"]=="2026-12-14" and r["manual_review"] and not r["claim_verified"] for r in result["records"]))
    def test_reject_untrusted_and_ambiguous(self):
        page='<tr><td>12/14/2026</td><a href="https://example.com/docview.aspx?id=1">Agenda</a><a href="/docview.aspx?id=2">Agenda and minutes</a></tr><tr><td>12/15/2026 Cancelled</td><a href="/docview.aspx?id=3">Agenda</a></tr><tr><td>12/16/2026 12/17/2026</td><a href="/docview.aspx?id=4">Agenda</a></tr>'
        self.assertEqual(extract(page,"Town Board")["records"],[])
    def test_deduplicate_and_image_label(self):
        page='<tr><td>December 14, 2026</td><a href="/docview.aspx?id=1"><img alt="Agenda"></a><a href="/docview.aspx?id=1">Agenda</a></tr>'
        self.assertEqual(len(extract(page,"Planning Board")["records"]),1)
    def test_invalid_date(self):
        self.assertEqual(extract('<tr>02/30/2026<a href="/docview.aspx?id=1">Agenda</a></tr>',"Town Board")["records"],[])

if __name__=="__main__":
    unittest.main()
