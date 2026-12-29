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

    def test_real_pdf_extraction(self):
        # Construct a minimal valid PDF with an original synthetic text fixture.
        stream=b"BT /F1 12 Tf 72 720 Td (Rezoning and commercial site plan) Tj ET"
        objects=[
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            b"<< /Length "+str(len(stream)).encode()+b" >>\nstream\n"+stream+b"\nendstream",
        ]
        raw=b"%PDF-1.4\n"
        offsets=[0]
        for i,obj in enumerate(objects,1):
            offsets.append(len(raw))
            raw+=str(i).encode()+b" 0 obj\n"+obj+b"\nendobj\n"
        start=len(raw)
        raw+=b"xref\n0 6\n0000000000 65535 f \n"
        for offset in offsets[1:]:
            raw+=f"{offset:010d} 00000 n \n".encode()
        raw+=b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n"+str(start).encode()+b"\n%%EOF\n"
        report=review_pdf("Durham","https://www.durhamnc.gov/fixture.pdf",raw)
        self.assertEqual(report["status"],"review_required")
        self.assertTrue(report["records"])
        self.assertFalse(report["publication_allowed"])

if __name__=="__main__":
    unittest.main()
