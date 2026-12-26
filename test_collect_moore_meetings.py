import unittest
from urllib.error import HTTPError
from collect_moore_meetings import collect, INDEXES

class MooreCollectorTests(unittest.TestCase):
    def test_sources_are_independent_and_review_only(self):
        calls=[]
        def get(url):
            calls.append(url)
            if url==INDEXES["foxfire"]:
                raise HTTPError(url,403,"Forbidden",None,None)
            return '<a href="/docs/agenda_2026-12-21.pdf">Town Council Agenda</a>'
        result=collect(get)
        self.assertEqual(calls,list(INDEXES.values()))
        self.assertEqual([r["status"] for r in result["sources"]],["references_discovered","restricted"])
        self.assertEqual(len(result["documents"]),1)
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["documents"][0]["publication_allowed"])
    def test_empty_and_unavailable_remain_distinct(self):
        def get(url):
            if url==INDEXES["foxfire"]:
                raise TimeoutError()
            return "<html>No matching PDFs</html>"
        result=collect(get)
        self.assertEqual([r["status"] for r in result["sources"]],["no_matching_references","source_error"])
        self.assertEqual(result["documents"],[])
