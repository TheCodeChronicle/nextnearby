import unittest
from moore_meeting_documents import discover
BASE="https://www.townofvassnc.gov/apps/boards/meetings/all.aspx"
class MeetingTests(unittest.TestCase):
    def test_dated_local_documents_only(self):
        html='<a href="/docs/agenda_2026-12-21.pdf">Town Council Agenda December 21, 2026</a>'
        html+='<a href="/docs/minutes_2026-12-10.pdf">Planning Board Minutes</a>'
        html+='<a href="https://example.org/agenda_2026-12-21.pdf">Agenda</a>'
        html+='<a href="/docs/agenda_2026-12-25.pdf">Agenda December 24, 2026</a>'
        html+='<a href="/docs/agenda_2026-12-26.pdf">Cancelled agenda</a>'
        rows=discover(html,"vass",BASE)
        self.assertEqual(len(rows),2)
        self.assertEqual([r["document_type"] for r in rows],["agenda","minutes"])
        self.assertEqual(rows[0]["board"],"Town Council")
        self.assertTrue(all(r["review_required"] and not r["publication_allowed"] for r in rows))
    def test_wrong_source(self):
        with self.assertRaises(ValueError):
            discover("", "vass", "https://example.org")
