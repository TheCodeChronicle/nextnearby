import unittest
from collect_regional_review import discover, collect
from vass_meeting_documents import discover as vass
class RegionalTests(unittest.TestCase):
    def test_links(self):
        base="https://www.vwpnc.org/agenda.aspx"
        html='<a href="/files/agenda.pdf">Planning agenda</a><a href="/files/agenda.pdf#page=2">Agenda</a><a href="https://example.org/agenda.pdf">Agenda</a><a href="/files/menu.pdf">Menu</a>'
        self.assertEqual(len(discover(html,base)),1)
        self.assertEqual(discover(html,base)[0]["url"],"https://www.vwpnc.org/files/agenda.pdf")
    def test_civicengage(self):
        base="https://www.moorecountync.gov/agendacenter"
        self.assertEqual(len(discover('<a href="/AgendaCenter/ViewFile/Agenda/_123">Agenda</a>',base)),1)
    def test_vass(self):
        html='<a href="/apps/boards/meetings/viewdoc/agenda.ashx?meetingid=123">December 14, 2026 agenda</a>'
        self.assertEqual(vass(html)[0]["meeting_date"],"2026-12-14")
    def test_review_isolation(self):
        base="https://www.vwpnc.org/agenda.aspx"
        report=collect([{"url":base,"areas":["Whispering Pines"]}],lambda url:'<a href="/agenda.pdf">Agenda</a>')
        self.assertFalse(report["publication_allowed"])
        self.assertIsNone(report["records"][0]["jurisdiction"])
        self.assertEqual(report["records"][0]["review_status"],"pending_manual_review")
    def test_failure(self):
        def fail(url): raise TimeoutError("timeout")
        report=collect([{"url":"https://www.vwpnc.org/agenda.aspx","areas":[]}],fail)
        self.assertEqual(report["sources"][0]["status"],"source_error")
if __name__=="__main__": unittest.main()
