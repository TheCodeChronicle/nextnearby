import unittest
from unittest.mock import MagicMock
from verify_apex_recovery import identity, verify

class ApexVerifierTests(unittest.TestCase):
    def row(self, candidate):
        return {"record_key":"fid:1","original_url":"https://www.apexnc.org/DocumentCenter/View/123",
                "document_availability_evidence":{"candidate_url":candidate}}

    def test_invalid_destinations_are_not_requested(self):
        for url in ("https://example.org/DocumentCenter/View/123",
                    "https://www.apexnc.org/DocumentCenter/View/124",
                    "https://www.apexnc.org/DocumentCenter/View/123?token=x",
                    "https://www.apexnc.org/DocumentCenter/View/123#page=1"):
            with self.subTest(url=url):
                opener=MagicMock()
                self.assertEqual(verify(self.row(url),opener)["status"],"identity_review")
                opener.open.assert_not_called()

    def test_pdf_signature_does_not_verify_claim(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.status=206
        response.headers={"Content-Type":"application/pdf"}
        response.read.return_value=b"%PDF-1.7"
        result=verify(self.row("https://www.apexnc.org/DocumentCenter/View/123/Plan"),opener)
        self.assertEqual(result["status"],"pdf_candidate")
        self.assertFalse(result["content_verified"])
        self.assertFalse(result["claim_verified"])
        self.assertFalse(result["publication_allowed"])
        response.read.assert_called_once_with(1024)
        self.assertEqual(opener.open.call_args.args[0].get_header("Range"),"bytes=0-1023")

    def test_html_is_not_pdf(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.status=200
        response.headers={"Content-Type":"text/html"}
        response.read.return_value=b"<html>Sign in</html>"
        self.assertEqual(verify(self.row("https://www.apexnc.org/DocumentCenter/View/123/Plan"),opener)["status"],"manual_content_review")

if __name__ == "__main__":
    unittest.main()
