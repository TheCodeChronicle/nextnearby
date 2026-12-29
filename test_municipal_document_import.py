import unittest
from unittest.mock import patch
from municipal_document_import import review_document, import_to_ledger
import tempfile
from pathlib import Path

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

    def test_end_to_end_ledger(self):
        raw=b'<tr><td>12/14/2026</td><a href="/docview.aspx?id=1">Agenda</a></tr>'
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"review.sqlite"
            first=import_to_ledger(raw,ledger_path=path,kind="html",source="aberdeen-town")
            self.assertEqual(first["ledger"]["status"],"stored")
            self.assertFalse(first["report"]["publication_allowed"])
            second=import_to_ledger(raw,ledger_path=path,kind="html",source="aberdeen-town")
            self.assertEqual(second["ledger"]["status"],"duplicate")
            conflict=import_to_ledger(raw,ledger_path=path,kind="html",source="aberdeen-planning")
            self.assertEqual(conflict["ledger"]["status"],"metadata_conflict")
            self.assertEqual(import_to_ledger(raw,ledger_path=path,kind="html",source="aberdeen-town")["ledger"]["status"],"duplicate")
    def test_empty_review_not_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"review.sqlite"
            result=import_to_ledger(b"<html>Empty</html>",ledger_path=path,kind="html",source="aberdeen-town")
            self.assertEqual(result["ledger"]["status"],"not_stored")
            self.assertFalse(path.exists())

if __name__=="__main__":
    unittest.main()
