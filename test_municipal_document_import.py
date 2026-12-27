import unittest
from unittest.mock import patch
from municipal_document_import import review_document

class UnifiedImportTests(unittest.TestCase):
    def test_html(self):
        raw=b'<tr><td>12/14/2026</td><a href="/docview.aspx?id=1">Agenda</a></tr>'
        result=review_document(raw,kind="html",source="aberdeen-town")
        self.assertEqual(result["document_kind"],"html")
        self.assertEqual(result["document_sha256"],result["snapshot_sha256"])
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["claim_verified"])
        self.assertTrue(result["manual_review"])
        self.assertEqual(len(result["records"]),1)
    def test_pdf_dispatch(self):
        with patch("municipal_document_import.review_pdf",return_value={"publication_allowed":False,"sha256":"a"*64,"records":[]}) as mock:
            result=review_document(b"fixture",kind="pdf",town="Durham",url="https://www.durhamnc.gov/file.pdf")
            mock.assert_called_once_with("Durham","https://www.durhamnc.gov/file.pdf",b"fixture")
            self.assertEqual(result["document_sha256"],"a"*64)
            self.assertEqual(result["document_kind"],"pdf")
    def test_invalid_metadata(self):
        for options in ({"kind":"zip"},{"kind":"html","town":"Durham"},{"kind":"pdf","source":"aberdeen-town"}):
            with self.assertRaises(ValueError):
                review_document(b"fixture",**options)
    def test_publication_boundary(self):
        with patch("municipal_document_import.review_pdf",return_value={"publication_allowed":True,"sha256":"a"*64}):
            with self.assertRaises(ValueError):
                review_document(b"fixture",kind="pdf")

if __name__=="__main__":
    unittest.main()
