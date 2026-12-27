import unittest
import hashlib
from municipal_pdf_import import review_pdf, MAX_BYTES
from subprocess import TimeoutExpired

class PDFReviewTests(unittest.TestCase):
    def test_evidence_boundary(self):
        raw=b"%PDF-1.4\nfixture"
        report=review_pdf("Durham","https://www.durhamnc.gov/document.pdf",raw,lambda _:["Rezoning and commercial site plan"])
        self.assertEqual(report["sha256"],hashlib.sha256(raw).hexdigest())
        self.assertFalse(report["publication_allowed"])
        self.assertEqual(report["status"],"review_required")
        self.assertTrue(report["records"])
        self.assertTrue(all(r["manual_review"] and not r["claim_verified"] for r in report["records"]))
    def test_reject(self):
        for town,url,raw in [("Durham","https://example.org/file.pdf",b"%PDF-1"),("Unknown","https://www.durhamnc.gov/file.pdf",b"%PDF-1"),("Durham","https://www.durhamnc.gov/file.pdf",b"not pdf"),("Aberdeen","https://www.townofaberdeen.net/file.pdf",b"%PDF-"+b"x"*MAX_BYTES)]:
            with self.subTest(town=town,url=url):
                with self.assertRaises(ValueError):
                    review_pdf(town,url,raw,lambda _:[])
    def test_empty_and_page_limit(self):
        args=("Aberdeen","https://www.townofaberdeen.net/file.pdf",b"%PDF-1")
        self.assertEqual(review_pdf(*args,lambda _:[" "])["status"],"no_text_manual_review")
        self.assertEqual(review_pdf(*args,lambda _:["No relevant content"]*20+["rezoning"])["records"],[])
    def test_timeout(self):
        def fail(_):
            raise TimeoutExpired("pdftotext",20)
        self.assertEqual(review_pdf("Durham","https://www.durhamnc.gov/file.pdf",b"%PDF-1",fail)["status"],"extraction_failed")

if __name__=="__main__":
    unittest.main()
