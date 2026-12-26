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

    def test_municipal_one_document_endpoints(self):
        prefix="/apps/boards/meetings/viewdoc/"
        html=''.join(f'<a href="{prefix}{kind}.ashx?meetingid=10791">download {kind.title()} (PDF) - December 14, 2026 6:00 PM Town Council Regular Meeting</a>' for kind in ("agenda","packet","minutes"))
        html+=f'<a href="{prefix}agenda.ashx?meetingid=10791&amp;extra=1">Agenda (PDF) - December 14, 2026</a>'
        html+=f'<a href="{prefix}agenda.ashx?meetingid=abc">Agenda (PDF) - December 14, 2026</a>'
        rows=discover(html,"vass",BASE)
        self.assertEqual(len(rows),3)
        self.assertEqual({r["document_type"] for r in rows},{"agenda","packet","minutes"})
        self.assertTrue(all(r["meeting_date"]=="2026-12-14" and r["board"]=="Town Council" and not r["publication_allowed"] for r in rows))

    def test_whispering_pines_document_filename(self):
        base="https://www.vwpnc.org/agendalist.aspx?categoryid=9973"
        html='<a href="/files/documents/PlanningandZoningBoardMinutes05-21-25081214071725AM1314.pdf">Minutes</a>'
        html+='<a href="/files/documents/PlanningandZoningBoardMinutes02-30-26081214071725AM1314.pdf">Minutes</a>'
        rows=discover(html,"whispering-pines",base)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["meeting_date"],"2025-05-21")
        self.assertEqual(rows[0]["board"],"Planning and Zoning Board")
        self.assertFalse(rows[0]["publication_allowed"])

    def test_canceled_whispering_pines_and_council_documents(self):
        base="https://www.vwpnc.org/agendalist.aspx?categoryid=9941"
        html='<a href="/files/documents/VillageCouncilAgenda12-09-26081214071725AM1314.pdf">Canceled Village Council Agenda</a>'
        html+='<a href="/files/documents/VillageCouncilMinutes12-10-26081214071725AM1314.pdf">Village Council Minutes</a>'
        html+='<a href="/files/documents/PlanningandZoningBoardAgenda12-11-26081214071725AM1314.pdf">Cancelled planning agenda</a>'
        rows=discover(html,"whispering-pines",base)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["board"],"Village Council")
        self.assertEqual(rows[0]["meeting_date"],"2026-12-10")
        self.assertEqual(rows[0]["document_type"],"minutes")
        self.assertFalse(rows[0]["publication_allowed"])
