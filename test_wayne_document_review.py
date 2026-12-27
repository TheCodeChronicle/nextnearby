import unittest
from unittest.mock import MagicMock, patch
from wayne_document_review import candidates, classify, build, review, MAX_BYTES, discover_children
URL = "https://www.waynegov.com/agenda.pdf"

class ReviewTests(unittest.TestCase):
    def test_dedup_and_guard(self):
        snapshot = {"publication_allowed": False, "sources": [
            {"id": i, "status": "scanned", "links": [{"url": URL}, {"url": "https://example.org/a"}]}
            for i in ["a", "b"]]}
        self.assertEqual(candidates(snapshot), [{"url": URL, "source_ids": ["a", "b"]}])
        self.assertFalse(build(snapshot, lambda row: row)["publication_allowed"])
        with self.assertRaises(ValueError):
            candidates(dict(snapshot, publication_allowed=True))
    def test_categories(self):
        hits = classify(["Proposed subdivision", "Restaurant rezoning"])
        self.assertEqual(hits[1]["categories"], ["rezoning", "commercial"])
        self.assertFalse(hits[0]["claim_verified"])
    def test_non_pdf(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = URL
        response.headers = {"Content-Type": "text/html"}
        response.read.return_value = b'<a href="/agenda.pdf">Agenda</a><a href="https://example.org/a.pdf">Minutes</a>'
        result = review({"url": URL}, opener)
        self.assertEqual(result["status"], "html_discovered")
        self.assertEqual(result["child_links"], [])
    def test_extraction(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = URL
        response.headers = {"Content-Type": "application/pdf"}
        response.read.return_value = b"%PDF-1.7"
        with patch("wayne_document_review.subprocess.run") as run:
            run.return_value.stdout = b"Proposed warehouse"
            result = review({"url": URL}, opener)
        self.assertEqual(result["status"], "extracted")
        self.assertEqual(result["evidence"][0]["categories"], ["industrial"])
        self.assertFalse(result["claim_verified"])
    def test_child_discovery(self):
        html = b'<a href="/DocumentCenter/View/42">Packet</a><a href="/agenda">Agenda</a><a href="https://example.org/a.pdf">PDF</a>'
        self.assertEqual(discover_children(html, URL), ["https://www.waynegov.com/DocumentCenter/View/42", "https://www.waynegov.com/agenda"])

    def test_bounded_traversal(self):
        snapshot = {"publication_allowed": False, "sources": [{"id": "a", "status": "scanned", "links": [{"url": URL}]}]}
        def fake(row):
            return dict(row, status="html_discovered", child_links=[URL + "?next=" + str(len(row["url"]))])
        result = build(snapshot, fake)
        self.assertEqual(len(result["documents"]), 3)
        self.assertFalse(result["publication_allowed"])

    def test_size(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = URL
        response.headers = {"Content-Type": "application/pdf"}
        response.read.return_value = b"x" * (MAX_BYTES + 1)
        self.assertEqual(review({"url": URL}, opener)["status"], "too_large")

if __name__ == "__main__":
    unittest.main()
