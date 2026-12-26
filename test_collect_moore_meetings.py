import unittest
from urllib.error import HTTPError
from collect_moore_meetings import collect, INDEXES, EXTRA_INDEXES

class MooreCollectorTests(unittest.TestCase):
    def test_sources_are_independent_and_review_only(self):
        calls=[]
        def get(url):
            calls.append(url)
            if url==INDEXES["foxfire"]:
                raise HTTPError(url,403,"Forbidden",None,None)
            if url==INDEXES["whispering-pines"]:
                return '<a href="/files/documents/PlanningandZoningBoardMinutes05-21-25081214071725AM1314.pdf">Minutes May 21, 2025</a>'
            return '<a href="/docs/agenda_2026-12-21.pdf">Town Council Agenda</a>'
        result=collect(get)
        self.assertEqual(calls,[*INDEXES.values(), *EXTRA_INDEXES.values()])
        self.assertEqual([r["status"] for r in result["sources"]],["references_discovered","restricted","references_discovered","references_discovered"])
        self.assertEqual(len(result["documents"]),3)
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["documents"][0]["publication_allowed"])
    def test_empty_and_unavailable_remain_distinct(self):
        def get(url):
            if url==INDEXES["foxfire"]:
                raise TimeoutError()
            return "<html>No matching PDFs</html>"
        result=collect(get)
        self.assertEqual([r["status"] for r in result["sources"]],["no_matching_references","source_error","no_matching_references","no_matching_references"])
        self.assertEqual(result["documents"],[])

    def test_council_archive_not_fetched_after_planning_restriction(self):
        calls=[]
        def get(url):
            calls.append(url)
            if url==INDEXES["whispering-pines"]:
                raise HTTPError(url,403,"Forbidden",None,None)
            return "<html></html>"
        result=collect(get)
        self.assertNotIn(EXTRA_INDEXES["whispering-pines"],calls)
        self.assertEqual(result["sources"][-1]["status"],"skipped_after_restriction")
