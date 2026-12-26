import unittest
from datetime import date
from urllib.error import HTTPError
from collect_moore_civicclerk import collect

class CountyReviewTests(unittest.TestCase):
    def test_review_only(self):
        event={"id":12,"categoryName":"Planning Board","startDateTime":"2026-12-10T18:00:00Z","isPublished":"Published","publishedFiles":[{"type":"Agenda","fileId":19}]}
        pages=iter([{"value":[event,dict(event,id=13,eventName="Canceled"),dict(event,id=14,categoryName="Library Board")]},{"value":[]}])
        report=collect(date(2026,12,26),lambda url:next(pages))
        self.assertEqual(report["status"],"references_discovered")
        self.assertEqual(len(report["documents"]),1)
        self.assertEqual(report["documents"][0]["file_id"],19)
        self.assertFalse(report["documents"][0]["publication_allowed"])
        self.assertEqual(report["documents"][0]["jurisdiction"],"Moore County")
    def test_restricted_stops(self):
        calls=[]
        def get(url):
            calls.append(url)
            raise HTTPError(url,403,"Forbidden",{},None)
        report=collect(date(2026,12,26),get)
        self.assertEqual(report["status"],"restricted")
        self.assertEqual(len(calls),1)
        self.assertEqual(report["documents"],[])
    def test_malformed_response(self):
        report=collect(date(2026,12,26),lambda url:{"value":"bad"})
        self.assertEqual(report["status"],"source_error")
        self.assertFalse(report["publication_allowed"])
