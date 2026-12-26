import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import TimeoutExpired
from review_apex_plan_titles import match_title, review, MAX_BYTES, second_pass, alternate_evidence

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

    @patch("review_apex_plan_titles.subprocess.run")
    @patch("review_apex_plan_titles.extract_text", return_value="Hopson Gateway")
    def test_extended_text_match_skips_ocr(self, extract, run):
        text, methods = second_pass(Path("source.pdf"), Path("title.txt"), "", ["hopson gateway"])
        self.assertEqual(methods, ["extended_text"])
        self.assertEqual(match_title(text, ["hopson gateway"]), ["hopson gateway"])
        run.assert_not_called()

    @patch("review_apex_plan_titles.subprocess.run")
    @patch("review_apex_plan_titles.extract_text", return_value="")
    def test_ocr_fallback_and_cleanup(self, extract, run):
        with TemporaryDirectory() as folder:
            pdf = Path(folder) / "source.pdf"
            def command(args, **kwargs):
                if args[0] == "pdftoppm":
                    (pdf.parent / "scan.png").write_bytes(b"mock")
                    return MagicMock()
                return MagicMock(stdout="Hopson Gateway")
            run.side_effect = command
            text, methods = second_pass(pdf, pdf.parent / "title.txt", "", ["hopson gateway"])
            self.assertEqual(methods, ["extended_text", "ocr"])
            self.assertIn("Hopson Gateway", text)
            self.assertEqual(run.call_count, 2)
            self.assertFalse((pdf.parent / "scan.png").exists())

    @patch("review_apex_plan_titles.subprocess.run", side_effect=TimeoutExpired("pdftoppm", 15))
    @patch("review_apex_plan_titles.extract_text", return_value="")
    def test_ocr_timeout_remains_unmatched(self, extract, run):
        with TemporaryDirectory() as folder:
            pdf = Path(folder) / "source.pdf"
            text, methods = second_pass(pdf, pdf.parent / "title.txt", "", ["hopson gateway"])
            self.assertEqual(text, "")
            self.assertEqual(methods.count("ocr_page_failed"), 2)
            self.assertEqual(run.call_count, 2)

    def test_sheetz_alternate_evidence(self):
        self.assertEqual(alternate_evidence("fid:724", "Sheetz — Old US Highway 1 — 6,139 square feet"),
                         ["brand", "location", "building_area"])
        self.assertEqual(alternate_evidence("fid:724", "Sheetz"), ["brand"])
        self.assertEqual(alternate_evidence("fid:724", "61390"), [])

    def test_ivy_gate_alternate_evidence(self):
        self.assertEqual(alternate_evidence("fid:725", "Camp Branch Lane, 50 residential lots, 20.72 acres"),
                         ["location", "unit_count", "site_area"])
        self.assertEqual(alternate_evidence("fid:725", "500 lots, 120.72 acres"), [])
        self.assertEqual(alternate_evidence("fid:710", "Camp Branch Lane"), [])

    @patch("review_apex_plan_titles.extract_text", return_value="Camp Branch Lane, 50 lots, 20.72 acres")
    def test_alternate_evidence_does_not_approve_publication(self, extract):
        opener = MagicMock()
        response = opener.open.return_value.__enter__.return_value
        response.status = 200
        response.headers = {}
        response.read.side_effect = [b"%PDF-1.4", b""]
        row = {"record_key": "fid:725", "original_url": "https://www.apexnc.org/DocumentCenter/View/55853",
               "document_availability_evidence": {"candidate_url": "https://www.apexnc.org/DocumentCenter/View/55853/Ivy-Gate-MSP"}}
        result = review(row, opener)
        self.assertEqual(result["status"], "manual_title_review")
        self.assertEqual(result["alternate_evidence_groups"], ["location", "unit_count", "site_area"])
        self.assertFalse(result["publication_allowed"])
        self.assertFalse(result["claim_verified"])
        self.assertFalse(result["content_verified"])

if __name__ == "__main__":
    unittest.main()
