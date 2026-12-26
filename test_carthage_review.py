import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from urllib.request import Request
from unittest.mock import patch
import carthage_review as cr

BASE = "https://www.townofcarthage.org/files/"
A = {"url":BASE+"packet.pdf","meeting_date":"2026-11-06"}
TEXT = "November 5th, 2026\nRZ-10-26: PARID 20010158 & 00003503\nRZ \u2013 08-26: PARID 00990242\nRZ-10-26 again"

class CarthageReview(unittest.TestCase):
    def test_ocr_page_limit(self):
        from unittest.mock import Mock
        with patch.object(cr.subprocess, "run", return_value=Mock(stdout="Pages: 25\n")) as run:
            with self.assertRaises(ValueError):
                cr.scan_text(Path("packet.pdf"), Path("."))
            self.assertEqual(run.call_count, 1)

    def test_ocr_short_scan(self):
        from unittest.mock import Mock
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "scan-1.png").touch()
            with patch.object(cr.subprocess, "run", side_effect=[Mock(stdout="Pages: 1\n"), Mock(), Mock(stdout="Planning Board public hearing RZ-10-26 for municipal review")]):
                self.assertIn("RZ-10-26", cr.scan_text(folder / "packet.pdf", folder))

    def test_cases_parcels(self):
        rows = {r["case"]:r for r in cr.extract(TEXT,A)}
        self.assertEqual(set(rows),{"RZ-10-26","RZ-08-26"})
        self.assertEqual(rows["RZ-10-26"]["parcels"],["00003503","20010158"])
        self.assertEqual(rows["RZ-08-26"]["parcels"],["00990242"])

    def test_date_and_review_only(self):
        for r in cr.extract(TEXT,A):
            self.assertIn("Listing date and document date differ.",r["questions"])
            self.assertFalse(r["publish"])

    def test_case_formats(self):
        self.assertEqual({r["case"] for r in cr.extract("UR-10-26-CFC ANX.26.01 PUD-01-26",A)},
                         {"UR-10-26-CFC","ANX.26.01","PUD-01-26"})

    def test_url_restrictions(self):
        for url in ["http://www.townofcarthage.org/files/a.pdf",
                    BASE+"%2e%2e/a.pdf",BASE+"%252e%252e/a.pdf",
                    BASE+"a.pdf?x=1","https://www.townofcarthage.org@evil.example/files/a.pdf"]:
            with self.assertRaises(ValueError):
                cr.validate_url(url)
        with self.assertRaises(ValueError):
            cr.MunicipalRedirect().redirect_request(Request(A["url"]),None,302,"Moved",{},"https://evil.example/a.pdf")

    def test_validation_before_fetch(self):
        with patch.object(cr,"read_packet") as reader:
            rows,errors=cr.collect([{"url":"https://example.com/a.pdf"}],reader)
            reader.assert_not_called()
            self.assertEqual(len(errors),1)

    def test_output_path(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)/"repo"
            root.mkdir()
            alias=Path(tmp)/"alias"
            alias.symlink_to(root,target_is_directory=True)
            for p in [root/"docs/report.json",alias/"report.json",Path(tmp)/"report.txt"]:
                with self.assertRaises(ValueError):
                    cr.output_path(p,root)
            self.assertEqual(cr.output_path(Path(tmp)/"report.json",root),Path(tmp)/"report.json")

    def test_failure_preserves_rows(self):
        old,_=cr.collect([A],lambda _:TEXT)
        for reader in [lambda _:"",lambda _:None]:
            rows,errors=cr.collect([A],reader,old)
            self.assertEqual(rows,old)
            self.assertEqual(len(errors),1)

    def test_access_denial_stops_requests(self):
        calls=[]
        def fail(url):
            calls.append(url)
            raise HTTPError(url,403,"Forbidden",None,None)
        rows,errors=cr.collect([A,dict(A,url=BASE+"other.pdf")],fail)
        self.assertEqual(len(calls),1)
        self.assertEqual(len(errors),2)

    def test_review_decision_preserved(self):
        old,_=cr.collect([A],lambda _:TEXT)
        old[0]["status"]="rejected"
        rows,_=cr.collect([A],lambda _:TEXT,old)
        self.assertEqual(rows[0]["status"],"rejected")

    def test_previous_evidence(self):
        old,_=cr.collect([A],lambda _:TEXT)
        rows,_=cr.collect([A],lambda _:"RZ-08-26 new evidence",old)
        row=next(r for r in rows if r["case"]=="RZ-08-26")
        self.assertIn("00990242",row["parcels"])
        self.assertTrue(row["prior_evidence"])

if __name__=="__main__":
    unittest.main()
