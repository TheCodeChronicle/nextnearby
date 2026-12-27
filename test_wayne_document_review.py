import unittest
from unittest.mock import MagicMock, patch
from wayne_document_review import candidates, classify, build, review, MAX_BYTES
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
        self.assertEqual(review({"url": URL}, opener)["status"], "not_pdf")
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
    def test_size(self):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.geturl.return_value = URL
        response.headers = {"Content-Type": "application/pdf"}
        response.read.return_value = b"x" * (MAX_BYTES + 1)
        self.assertEqual(review({"url": URL}, opener)["status"], "too_large")

if __name__ == "__main__":
    unittest.main()
