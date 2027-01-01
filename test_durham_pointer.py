import unittest
from unittest.mock import patch
import durham_agendas as d


class CouncilLink(unittest.TestCase):
    row = dict(id="rss3581", meeting_date="2026-09-24",
               board="Durham City Council Work Session",
               url=d.CENTER + "/ViewFile/Agenda/_09242026-3581")
    link = "1 Annotation " + d.ONBASE + "Meetings/ViewMeeting?id=762&doctype=1"
    title = "Work Session Agenda Thursday, September 24, 2026 - 1 PM"

    def resolve(self, links=link, title=title, raw=b"%PDF-"):
        with patch("subprocess.run") as run:
            run.return_value.stdout = links
            return d.linked_council(self.row, raw, self.urls.append, lambda _: title)

    def setUp(self):
        self.urls = []

    def test_provenance(self):
        row, _ = self.resolve()
        self.assertEqual(row["pointer_url"], self.row["url"])
        self.assertEqual(self.urls, [d.ONBASE + "Documents/ViewAgenda?meetingId=762&type=agenda&doctype=1"])

    def test_wrong_meeting(self):
        for title in (self.title.replace("24", "25"), self.title.replace("Work Session", "Action")):
            with self.assertRaises(ValueError):
                self.resolve(title=title)

    def test_reject_without_download(self):
        for args in (dict(links=self.link.replace("durhamnc.gov", "example.org")),
                     dict(links=self.link+"\n"+self.link.replace("762", "763")), dict(raw=b"html")):
            with self.assertRaises(ValueError):
                self.resolve(**args)
        self.assertFalse(self.urls)
