import unittest
from unittest.mock import MagicMock
from review_apex_plan_titles import match_title, review, MAX_BYTES

class ApexTitleTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(match_title("NC Children's Health — GRADING", ["childrens health","grading"]), ["childrens health","grading"])
    def test_phase_tokens(self):
        self.assertEqual(match_title("Apex Gateway 2C South", ["apex gateway","2b2"]), ["apex gateway"])
        self.assertEqual(match_title("Industrial 20", ["industrial","2"]), ["industrial"])
    def row(self, url):
        return {"record_key":"fid:710","original_url":"https://www.apexnc.org/DocumentCenter/View/54535","document_availability_evidence":{"candidate_url":url}}
    def test_mismatched_id(self):
        opener=MagicMock()
        self.assertEqual(review(self.row("https://www.apexnc.org/DocumentCenter/View/999"),opener)["status"],"identity_review")
        opener.open.assert_not_called()
    def test_non_pdf(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.status=200
        response.headers={}
        response.read.side_effect=[b"<html>Not a PDF</html>", b""]
        result=review(self.row("https://www.apexnc.org/DocumentCenter/View/54535/Plan"),opener)
        self.assertEqual(result["status"],"non_pdf")
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["content_verified"])
        self.assertEqual(response.read.call_count,2)
        self.assertEqual(response.read.call_args_list[0].args[0],65536)

    def test_declared_oversize_skips_body(self):
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.status=200
        response.headers={"Content-Length":str(MAX_BYTES+1)}
        result=review(self.row("https://www.apexnc.org/DocumentCenter/View/54535/Plan"),opener)
        self.assertEqual(result["status"],"size_limit")
        self.assertEqual(result["declared_bytes"],MAX_BYTES+1)
        response.read.assert_not_called()

    def test_large_document_budget(self):
        url="https://www.apexnc.org/DocumentCenter/View/54535/Plan"
        opener=MagicMock()
        response=opener.open.return_value.__enter__.return_value
        response.status=200
        response.headers={"Content-Length":str(13*1024*1024)}
        response.read.side_effect=[b"<html>Not a PDF</html>",b""]
        self.assertEqual(review(self.row(url),opener)["status"],"size_limit")
        response.read.assert_not_called()
        self.assertEqual(review(self.row(url),opener,max_bytes=64*1024*1024)["status"],"non_pdf")
        with self.assertRaises(ValueError):
            review(self.row(url),opener,max_bytes=65*1024*1024)

if __name__ == "__main__":
    unittest.main()
