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

    def test_minutes_discovery_only_published_past_events(self):
        event={"id":12,"categoryName":"Board of Commissioners","startDateTime":"2026-11-17T18:00:00Z","isPublished":"Published","publishedFiles":[{"type":"Minutes","fileId":19},{"type":"Draft Minutes","fileId":20},{"type":"Agenda","fileId":21}]}
        pages=iter([{"value":[event,dict(event,id=13,isPublished="Unpublished"),dict(event,id=14,startDateTime="2027-01-03T18:00:00Z",publishedFiles=[{"type":"Minutes","fileId":22}])]},{"value":[]}])
        report=collect(date(2026,12,26),lambda url:next(pages))
        self.assertEqual(report["document_type_counts"],{"agenda":1,"minutes":1})
        self.assertEqual({r["file_id"] for r in report["documents"]},{19,21})
        self.assertTrue(all(not r["publication_allowed"] for r in report["documents"]))

    def test_minutes_require_explicit_publication_and_no_draft_label(self):
        event={"id":12,"categoryName":"Board of Commissioners","startDateTime":"2026-11-17T18:00:00Z","isPublished":"Published","publishedFiles":[{"type":"Minutes","fileId":19},{"type":"Minutes","fileId":20,"title":"Draft meeting minutes"},{"type":"Minutes","fileId":21,"fileName":"Unapproved minutes.pdf"}]}
        missing=dict(event,id=13,publishedFiles=[{"type":"Minutes","fileId":22}])
        missing.pop("isPublished")
        pages=iter([{"value":[event,missing]},{"value":[]}])
        report=collect(date(2026,12,26),lambda url:next(pages))
        self.assertEqual(report["document_type_counts"],{"agenda":0,"minutes":1})
        self.assertEqual([r["file_id"] for r in report["documents"]],[19])
