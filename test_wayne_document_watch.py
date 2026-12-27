import unittest
from wayne_document_watch import extract, compare, build, scan, LIMIT, retry_scan
from unittest.mock import MagicMock

BASE = "https://www.waynegov.com/522/Planning-Board"

class DocumentWatchTests(unittest.TestCase):
    def test_links(self):
        html = '<a href="/agenda/1.pdf">Agenda</a><a href="/agenda/1.pdf#page=2">Agenda</a><a href="/minutes/2">Minutes</a><a href="https://example.org/agenda">Agenda</a><a href="/contact">Contact</a>'
        links, fingerprint = extract(html, BASE)
        self.assertEqual(len(links), 2)
        self.assertTrue(all(x["manual_review"] for x in links))
        self.assertEqual(len(fingerprint), 64)
    def test_change(self):
        def row(html):
            links, fingerprint = extract(html, BASE)
            return {"id":"board","status":"scanned","links":links,"link_fingerprint":fingerprint,"content_fingerprint":fingerprint}
        old = {"sources":[row('<a href="/agenda/1">Agenda</a>')]}
        current = {"sources":[row('<a href="/agenda/1">Agenda</a><a href="/minutes/2">Minutes</a>')]}
        result = compare(current, old)["sources"][0]
        self.assertEqual(result["change"],"changed")
        self.assertEqual(len(result["new_links"]),1)
        self.assertTrue(result["page_bytes_changed"])
        self.assertEqual(compare(current, current)["sources"][0]["change"],"unchanged")
        self.assertEqual(compare(current, {})["sources"][0]["change"],"baseline")
    def test_failed_source(self):
        self.assertEqual(compare({"sources":[{"id":"board","status":"unavailable"}]}, {})["sources"][0]["change"],"unknown")
    def test_stale_recovery(self):
        old = {"checked_at": "2026-12-26", "publication_allowed": False, "sources": [
            {"id":"board", "url":BASE, "status":"scanned", "links":[], "link_fingerprint":"a", "content_fingerprint":"b"}]}
        failed = {"checked_at":"2026-12-27", "sources":[{"id":"board","url":BASE,"status":"unavailable"}]}
        first = compare(failed, old)
        self.assertEqual(first["sources"][0]["last_success"]["checked_at"], "2026-12-26")
        second = compare({"checked_at":"2026-12-28","sources":[{"id":"board","url":BASE,"status":"unavailable"}]}, first)
        self.assertEqual(second["sources"][0]["evidence_freshness"], "stale")
        restored = compare({"sources":[dict(old["sources"][0])]}, second)
        self.assertEqual(restored["sources"][0]["change"], "unchanged")

    def test_retry(self):
        fetch = MagicMock(side_effect=[{"status":"unavailable","http_status":503},{"status":"scanned"}])
        pause = MagicMock()
        self.assertEqual(retry_scan({}, fetch, pause)["attempts"], 2)
        pause.assert_called_once_with(2)
        fetch = MagicMock(return_value={"status":"unavailable","http_status":403})
        self.assertEqual(retry_scan({}, fetch, pause)["attempts"], 1)

    def test_size(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.geturl.return_value=BASE
        response.headers={"Content-Type":"text/html"}
        response.read.return_value=b"x"*(LIMIT+1)
        self.assertEqual(scan({"id":"board","url":BASE},opener)["status"],"response_too_large")
    def test_publication_guard(self):
        with self.assertRaises(ValueError):
            build({"publication_allowed":True,"sources":[]})
        self.assertFalse(build({"publication_allowed":False,"sources":[]})["publication_allowed"])

if __name__=="__main__":
    unittest.main()
